import time
import pandas as pd
import random
import os
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================

CSV_FILE = "sourcing_f6s_final.csv"
TARGET_URL = "https://www.f6s.com/jobs?min_salary=3000&sort=newest"
TARGET_COUNT = 100

# Filtre Géographique (Liste stricte)
TARGET_LOCATIONS = [
    "France", "Germany", "United Kingdom", "Spain", "Italy", "Netherlands", "Sweden",
    "Portugal", "Belgium", "Switzerland", "Poland", "Estonia", "Berlin", "London", "Paris",
    "Nigeria", "Kenya", "South Africa", "Egypt", "Morocco", "Senegal", "Tunisia",
    "Ghana", "Rwanda", "Ivory Coast", "Lagos", "Nairobi", "Cape Town"
]

# Mots-clés Job (Pour valider la tech)
TECH_KEYWORDS = [
    "Developer", "Engineer", "Data", "AI", "Machine Learning", "Product",
    "Tech", "Full Stack", "Frontend", "Backend", "Security", "Cyber",
    "SaaS", "Cloud", "Blockchain", "Fintech"
]
# ==========================================

def save_data(new_data):
    if not new_data: return
    df = pd.DataFrame(new_data)
    if os.path.exists(CSV_FILE):
        df_old = pd.read_csv(CSV_FILE)
        df_final = pd.concat([df_old, df], ignore_index=True)
    else:
        df_final = df
    df_final.drop_duplicates(subset=["Company"], inplace=True)
    df_final.to_csv(CSV_FILE, index=False)

def main():
    print("🚀 Démarrage en mode STEALTH (Anti-Bot)...")

    # Configuration "Indétectable"
    options = uc.ChromeOptions()
    # options.add_argument("--headless") # Ne pas activer headless au début pour vérifier si ça passe

    # Lancement du driver spécial
    driver = uc.Chrome(options=options)

    leads_session = []
    unique_companies = set()

    try:
        driver.get(TARGET_URL)

        # ⚠️ PAUSE DE SÉCURITÉ : Si un Captcha apparait, tu as 15 secondes pour le résoudre manuellement
        print("⏳ Tu as 10 secondes pour vérifier si la page a chargé (ou résoudre un captcha manuel)...")
        time.sleep(10)

        # Gestion bannière cookies (si elle apparait)
        try:
            cookie_btn = driver.find_element(By.ID, "onetrust-accept-btn-handler") # ID fréquent, peut varier
            cookie_btn.click()
        except:
            pass

        print("🔎 Analyse des offres...")

        # On boucle jusqu'à avoir le compte
        scroll_fails = 0

        while len(unique_companies) < TARGET_COUNT:

            # Récupération des items (Basé sur ton screenshot: class="bordered-list-item")
            cards = driver.find_elements(By.CSS_SELECTOR, ".bordered-list-item")

            found_new = False

            for card in cards:
                try:
                    # 1. Récupération Nom et URL
                    # D'après ton screen: div.subtitle > span > a
                    subtitle_div = card.find_element(By.CSS_SELECTOR, ".subtitle")
                    link_elem = subtitle_div.find_element(By.TAG_NAME, "a")

                    company_name = link_elem.text.strip()
                    company_url = link_elem.get_attribute("href")

                    if company_name in unique_companies:
                        continue

                    # 2. Récupération Job Title
                    job_title = card.find_element(By.CSS_SELECTOR, ".title").text.strip()

                    # 3. Récupération Localisation
                    # Le texte est dans le span parent, mais mélangé avec le lien.
                    # On prend tout le texte du span et on enlève le nom de la boite.
                    span_elem = subtitle_div.find_element(By.CSS_SELECTOR, "span")
                    full_text = span_elem.text # ex: "MustAkbar • Los Angeles, United States • Remote"

                    # Nettoyage
                    location_clean = full_text.replace(company_name, "").replace("•", "").strip()

                    # --- FILTRAGE ---
                    is_geo_ok = any(loc.lower() in location_clean.lower() for loc in TARGET_LOCATIONS)
                    is_tech_ok = any(kw.lower() in job_title.lower() for kw in TECH_KEYWORDS)

                    if is_geo_ok and is_tech_ok:
                        print(f"✅ MATCH : {company_name} | {location_clean}")
                        unique_companies.add(company_name)
                        leads_session.append({
                            "Company": company_name,
                            "Job": job_title,
                            "Location": location_clean,
                            "URL": company_url
                        })
                        found_new = True

                        if len(unique_companies) >= TARGET_COUNT:
                            break

                except Exception:
                    continue # On ignore les erreurs sur une carte spécifique

            # Sauvegarde intermédiaire
            save_data(leads_session)
            leads_session = [] # On vide le tampon

            if len(unique_companies) >= TARGET_COUNT:
                print("🎯 Objectif atteint !")
                break

            # SCROLL
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(2, 4))

            if not found_new:
                scroll_fails += 1
                if scroll_fails > 5:
                    print("⚠️ Fin de liste ou blocage.")
                    break
            else:
                scroll_fails = 0

    except Exception as e:
        print(f"Erreur : {e}")
    finally:
        print(f"🏁 Fini. {len(unique_companies)} startups trouvées.")
        driver.quit()

if __name__ == "__main__":
    main()
