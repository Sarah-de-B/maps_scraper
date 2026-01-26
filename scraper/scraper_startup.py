import time
import re
import pandas as pd
import random
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# ==========================================
# ⚙️ CONFIGURATION : SOURCING TECH (AVEC LIENS)
# ==========================================

CSV_FILE = "sourcing_tech_avolta.csv"
HISTORY_FILE = "history_tech.txt"
SITE = "site:welcometothejungle.com"

# Requête avec "OR" pour maximiser les résultats
KEYWORDS_STRING = '(SaaS OR B2B OR Marketplace OR Deeptech OR AI OR Impact OR Cleantech OR Fintech)'

VILLES_A_SCRAPER = [
    "Paris", "Lyon", "Nantes", "Bordeaux", "Lille", "Toulouse",
    "Montpellier", "Rennes", "Sophia Antipolis", "Grenoble"
]

GENRES = [
    "Levée de fonds",
    "Recrute",
    "CEO",
    "Founder",
    "Growth"
]
# ==========================================

def extract_emails(text):
    return re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)

def random_sleep(min_s, max_s):
    time.sleep(random.uniform(min_s, max_s))

def load_existing_names():
    if os.path.exists(CSV_FILE):
        try:
            df = pd.read_csv(CSV_FILE)
            return set(df["name"].tolist())
        except:
            return set()
    return set()

def load_processed_cities():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return set(line.strip() for line in f.readlines())
    return set()

def mark_city_done(city):
    with open(HISTORY_FILE, "a") as f:
        f.write(f"{city}\n")

def main():
    existing_names = load_existing_names()
    processed_cities = load_processed_cities()

    print(f"🛡️  Base actuelle : {len(existing_names)} boites en stock.")
    print(f"🗺️  Villes terminées : {len(processed_cities)}")

    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    print("🚀 Démarrage du robot Sourcing Tech...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    leads_session = []

    try:
        driver.get("https://www.google.com")
        time.sleep(2)

        try:
            boutons = driver.find_elements(By.XPATH, "//*[contains(text(), 'refuser')]")
            if boutons:
                driver.execute_script("arguments[0].click();", boutons[-1])
                time.sleep(2)
        except:
            pass

        for ville in VILLES_A_SCRAPER:
            if ville in processed_cities:
                print(f"⏩ {ville} déjà faite -> On passe.")
                continue

            print(f"📍 ARRIVÉE À : {ville}")

            for genre in GENRES:
                query = f'{SITE} {KEYWORDS_STRING} "{genre}" "{ville}"'
                print(f"   🔎 Scan : {genre}...")

                try:
                    try:
                        search_box = driver.find_element(By.NAME, "q")
                    except:
                        search_box = driver.find_element(By.TAG_NAME, "textarea")

                    search_box.clear()
                    search_box.send_keys(query)
                    search_box.send_keys(Keys.ENTER)
                    random_sleep(4.0, 7.0)

                    for page in range(2):
                        try:
                            results = driver.find_elements(By.XPATH, '//*[@id="rso"]/div')

                            for result in results:
                                try:
                                    text = result.text
                                    if not text.strip(): continue

                                    # --- NOUVEAU : RÉCUPÉRATION DU LIEN ---
                                    try:
                                        # On cherche la première balise <a> (lien) dans le bloc résultat
                                        link_element = result.find_element(By.TAG_NAME, "a")
                                        url_link = link_element.get_attribute("href")
                                    except:
                                        url_link = "Non disponible"
                                    # --------------------------------------

                                    # Nettoyage du Nom
                                    lines = text.split("\n")
                                    raw_title = lines[0]

                                    if " - " in raw_title:
                                        name = raw_title.split(" - ")[0]
                                    elif " | " in raw_title:
                                        name = raw_title.split(" | ")[0]
                                    else:
                                        name = raw_title

                                    name = name.strip()

                                    if name in existing_names:
                                        continue

                                    found_emails = extract_emails(text)
                                    email_display = found_emails[0] if found_emails else "À enrichir"

                                    print(f"      🏢 PÉPITE : {name} -> 🔗 {url_link[:30]}...")

                                    leads_session.append({
                                        "name": name,
                                        "email": email_display,
                                        "city": ville,
                                        "genre": genre,
                                        "source": "WTTJ",
                                        "url": url_link # On ajoute la colonne URL ici
                                    })
                                    existing_names.add(name)

                                except:
                                    continue

                            try:
                                next_btn = driver.find_element(By.ID, "pnnext")
                                driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                                random_sleep(2, 4)
                                next_btn.click()
                                random_sleep(4, 7)
                            except:
                                break
                        except:
                            break

                    if leads_session:
                        df = pd.DataFrame(leads_session)
                        if os.path.exists(CSV_FILE):
                            df_old = pd.read_csv(CSV_FILE)
                            df_final = pd.concat([df_old, df], ignore_index=True)
                        else:
                            df_final = df

                        df_final.drop_duplicates(subset=["name"], inplace=True)
                        df_final.to_csv(CSV_FILE, index=False)
                        leads_session = []
                        print("      💾 Sauvegardé.")

                except Exception as e:
                    print(f"❌ Erreur recherche : {e}")
                    driver.get("https://www.google.com")
                    random_sleep(5, 10)

                random_sleep(3, 6)

            mark_city_done(ville)
            print(f"✅ {ville} terminée.")
            random_sleep(8, 15)

    except Exception as e:
        print(f"❌ Erreur Critique : {e}")

    finally:
        print("🏁 Fin de mission.")
        driver.quit()

if __name__ == "__main__":
    main()
