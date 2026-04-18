import time
import pandas as pd
import requests
import os
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By

# ==========================================
# ⚙️ CONFIGURATION DU SOURCING BPIFRANCE
# ==========================================

CSV_FILE = "dealflow_agoranov_idf.csv"
TARGET_URL = "https://www.agoranov.com/startups"
TARGET_COUNT = 15 # Nombre de pépites qualifiées qu'on veut extraire

# Filtres API
IDF_ZIP_CODES = ('75', '77', '78', '91', '92', '93', '94', '95')
# ==========================================

def save_data(new_data):
    if not new_data: return
    df = pd.DataFrame(new_data)
    if os.path.exists(CSV_FILE):
        df_old = pd.read_csv(CSV_FILE)
        df_final = pd.concat([df_old, df], ignore_index=True)
    else:
        df_final = df
    df_final.drop_duplicates(subset=["Startup"], inplace=True)
    df_final.to_csv(CSV_FILE, index=False)
    print(f"💾 Sauvegarde réussie ! ({len(df_final)} startups dans le CSV)")

def fetch_data_gouv(company_name):
    """
    Interroge l'API Open Data du Gouvernement.
    Retourne un dictionnaire si elle est en IDF, sinon None.
    """
    endpoint = f"https://recherche-entreprises.api.gouv.fr/search?q={company_name}&page=1&per_page=1"

    try:
        response = requests.get(endpoint)
        if response.status_code == 200:
            data = response.json()

            if data.get("results"):
                company = data["results"][0]

                # 1. Vérification du Code Postal (IDF)
                cp = str(company.get("siege", {}).get("code_postal", ""))
                if not cp.startswith(IDF_ZIP_CODES):
                    return None

                # 2. Récupération Date & CEO
                date_creation = company.get("date_creation", "N/A")
                dirigeants = company.get("dirigeants", [])
                ceo_name = "Non renseigné"

                if dirigeants:
                    ceo = dirigeants[0]
                    ceo_name = f"{ceo.get('prenoms', '')} {ceo.get('nom', '')}".strip()

                return {
                    "Startup": company_name, # On garde le nom tel qu'il a été scrappé
                    "Dirigeant(s)": ceo_name,
                    "Date_Creation": date_creation,
                    "Code_Postal": cp
                }
    except Exception as e:
        print(f"⚠️ Erreur API pour {company_name}: {e}")
    return None

def main():
    print("🚀 Démarrage du Crawler Agoranov + API Gouv...")

    options = uc.ChromeOptions()
    driver = uc.Chrome(options=options)

    leads_session = []
    unique_companies = set()

    try:
        driver.get(TARGET_URL)

        print("⏳ Attente de 10s pour charger le DOM de l'incubateur...")
        time.sleep(10) # Tu peux scroll manuellement ici si le site est en "lazy loading"

        print("🔎 Extraction avancée des données (Nom, Catégorie, Web)...")

        # 🎯 ON CIBLE LE CONTENEUR GLOBAL DE CHAQUE STARTUP (basé sur ton screenshot)
        cards = driver.find_elements(By.CSS_SELECTOR, 'div[role="listitem"]')

        for card in cards:
            if len(unique_companies) >= TARGET_COUNT:
                break

            try:
                # 1. Extraction du Nom
                name_elem = card.find_element(By.CSS_SELECTOR, "h3.product-h3")
                company_name = name_elem.text.strip()

                if not company_name or company_name in unique_companies:
                    continue

                # 2. Extraction de la Catégorie (la première non-cachée)
                try:
                    cat_elem = card.find_element(By.CSS_SELECTOR, "div.categorie:not(.hide)")
                    category = cat_elem.text.strip()
                except:
                    category = "Non précisée"

                # 3. Extraction du Site Web
                try:
                    link_elem = card.find_element(By.CSS_SELECTOR, "a.link-block-18")
                    website_url = link_elem.get_attribute("href")
                except:
                    website_url = "Pas de site"

                print(f"🔍 Analyse de : {company_name} [{category}]...")

                # --- INTERROGATION DE L'API PUBLIQUE ---
                api_result = fetch_data_gouv(company_name)

                if api_result:
                    print(f"✅ MATCH IDF AMORÇAGE : {company_name} (Secteur: {category})")
                    unique_companies.add(company_name)

                    # On fusionne les données scrappées et les données API
                    api_result["Catégorie"] = category
                    api_result["Site_Web"] = website_url

                    leads_session.append(api_result)

                    # Sauvegarde intermédiaire
                    save_data(leads_session)
                    leads_session = []
                else:
                    print(f"❌ Rejeté (Hors IDF ou introuvable) : {company_name}")

                # Pause anti-ban API
                time.sleep(0.5)

            except Exception as e:
                # Si une carte plante (ex: pas de balise H3), on passe à la suivante
                continue

    except Exception as e:
        print(f"Erreur globale : {e}")
    finally:
        print(f"🏁 Fini. {len(unique_companies)} pépites d'amorçage extraites avec succès.")
        driver.quit()

if __name__ == "__main__":
    main()
