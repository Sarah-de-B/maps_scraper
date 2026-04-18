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
                date_creation = company.get("date_creation", "N/A")

                if not cp.startswith(IDF_ZIP_CODES) or date_creation == "N/A" or date_creation < "2024-01-01":
                    return None

                # 2. Récupération Date & CEO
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

        print("⏳ Attente de chargement initial...")
        time.sleep(5)

        print("🔄 Clic sur le bouton de tri 'Promo' pour afficher les plus récentes...")
        try:
            # On cible le bouton grâce à son attribut exclusif Finsweet vu sur ton image
            sort_button = driver.find_element(By.CSS_SELECTOR, 'a[fs-cmssort-field="annee"]')

            # On utilise Javascript pour cliquer (ça évite les bugs si un menu superpose le bouton)
            driver.execute_script("arguments[0].click();", sort_button)

            # On laisse 4 grosses secondes à la page pour réorganiser toutes les cartes
            time.sleep(4)
        except Exception as e:
            print(f"⚠️ Impossible de cliquer sur le tri : {e}")
        # =========================================

        # =========================================
        # 📜 LE SCROLL AUTOMATIQUE (Conservé comme tu l'as demandé)
        # =========================================
        print("📜 Descente sur la page...")
        for _ in range(4): # Tu peux ajuster le nombre de scrolls
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
        # =========================================

        print("🔎 Extraction avancée des données...")

        # =========================================
        # 📜 LE NOUVEAU FIX : LE SCROLL AUTOMATIQUE
        # =========================================
        print("📜 Descente sur la page pour charger les promos 2025/2026...")
        for _ in range(6): # On scroll 6 fois vers le bas
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2) # On attend que les nouvelles cartes apparaissent
        # =========================================

        print("🔎 Extraction avancée des données...")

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

                # 🛑 EARLY FILTER (Filtre visuel sur Agoranov)
                date_elems = card.find_elements(By.CSS_SELECTOR, "div.div-date")
                promo_text = " ".join([
                    elem.get_attribute("textContent").strip()
                    for elem in date_elems
                    if elem.get_attribute("textContent")
                ])

                if "2025" not in promo_text and "2026" not in promo_text:
                    # On affiche ce qu'on ignore pour être sûr que le bot travaille !
                    print(f"⏭️ Ignoré (Trop vieux) : {company_name} - Promo lue : {promo_text}")
                    continue

                # 2. Extraction de la Catégorie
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

                # 💰 NOUVEAU : Extraction des Fonds Levés
                # =========================================
                try:
                    # On cible l'attribut infaillible de Finsweet
                    fonds_elem = card.find_element(By.CSS_SELECTOR, 'div[fs-cmssort-field="fonds"]')
                    fonds_leves = fonds_elem.get_attribute("textContent").strip()

                    # Si l'élément est trouvé mais qu'il est vide
                    if not fonds_leves:
                        fonds_leves = "N/A"
                except:
                    fonds_leves = "N/A"
                # =========================================

                print(f"🔍 Cible Potentielle : {company_name} [{category}] - Levée : {fonds_leves}...")

                # --- INTERROGATION DE L'API PUBLIQUE ---
                api_result = fetch_data_gouv(company_name)

                if api_result:
                    print(f"✅ MATCH IDF AMORÇAGE : {company_name} (Secteur: {category})")
                    unique_companies.add(company_name)

                    # On ajoute TOUTES nos datas enrichies au dictionnaire final
                    api_result["Catégorie"] = category
                    api_result["Site_Web"] = website_url
                    api_result["Fonds_Levés"] = fonds_leves  # 👈 On n'oublie pas de l'ajouter ici pour le CSV !

                    leads_session.append(api_result)
                    save_data(leads_session)
                    leads_session = []
                else:
                    print(f"❌ Rejeté par l'API (Hors IDF ou introuvable) : {company_name}")

                time.sleep(0.5)

            except Exception as e:
                continue

    except Exception as e:
        print(f"Erreur globale : {e}")
    finally:
        print(f"🏁 Fini. {len(unique_companies)} pépites d'amorçage extraites avec succès.")
        driver.quit()
if __name__ == "__main__":
    main()
