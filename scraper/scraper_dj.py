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
# ⚙️ CONFIGURATION : MISSION PAYS DE LA LOIRE
# ==========================================

# 1. FICHIER DE BASE (C'est lui qui évite les doublons)
CSV_FILE = "leads_djs_master.csv"
HISTORY_FILE = "history_villes.txt"

# 2. CIBLES
KEYWORDS = ["DJ", "Booking"]
# Pour passer à Facebook plus tard, tu mettras : SITE = "site:facebook.com"
SITE = "site:soundcloud.com"

# 3. LISTE DES VILLES (100% Pays de la Loire)
# J'ai mis les grandes villes + les villes côtières actives l'été
VILLES_A_SCRAPER = [
    # --- Les Géantes (> 200k) ---
    "Marseille"]

# 4. GENRES (Pour bien quadriller la zone)
GENRES = ["Techno", "House", "Electro", "Deep House", "Disco"]

# =====================

def extract_emails(text):
    return re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)

def random_sleep(min_s, max_s):
    time.sleep(random.uniform(min_s, max_s))

def load_existing_emails():
    """Charge TOUS les emails connus (SoundCloud, FB, etc.)"""
    if os.path.exists(CSV_FILE):
        try:
            df = pd.read_csv(CSV_FILE)
            # On retourne un 'set' pour une recherche ultra-rapide
            return set(df["email"].tolist())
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
    existing_emails = load_existing_emails()
    processed_cities = load_processed_cities()

    print(f"🛡️  Système Anti-Doublon activé : {len(existing_emails)} emails déjà protégés.")
    print(f"🗺️  Villes déjà traitées : {len(processed_cities)}")

    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    print("🚀 Démarrage du robot Pays de la Loire...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    leads_session = []

    try:
        driver.get("https://www.google.com")

        time.sleep(2)

        # Gestion cookies Google (bouton "Tout refuser" ou "Accepter")
        try:
            boutons = driver.find_elements(By.XPATH, "//*[contains(text(), 'refuser')]")
            if boutons:
                driver.execute_script("arguments[0].click();", boutons[-1])
                print("✅ Cookies refusés.")
                time.sleep(2)
        except:
            pass



        for ville in VILLES_A_SCRAPER:

            if ville in processed_cities:
                print(f"⏩ {ville} déjà faite -> On passe.")
                continue

            print(f"📍 ARRIVÉE À : {ville}")

            for genre in GENRES:
                # Ex: site:soundcloud.com "DJ" "Booking" "Techno" "Nantes" "@gmail.com"
                query_keywords = " ".join([f'"{k}"' for k in KEYWORDS])
                query = f'{SITE} {query_keywords} "{genre}" "{ville}" "@gmail.com"'

                print(f"   🔎 Scan : {genre}...")

                try:
                    try:
                        search_box = driver.find_element(By.NAME, "q")
                    except:
                        search_box = driver.find_element(By.TAG_NAME, "textarea")

                    search_box.clear()
                    search_box.send_keys(query)
                    search_box.send_keys(Keys.ENTER)
                    random_sleep(5.0, 8.0)

                    # Scan de 2 pages par genre pour rester discret
                    for page in range(2):
                        try:
                            # Sélecteur "Blindé" (celui qui marche)
                            results = driver.find_elements(By.XPATH, '//*[@id="rso"]/div')

                            for result in results:
                                try:
                                    text = result.text
                                    if not text.strip(): continue

                                    found_emails = extract_emails(text)

                                    if found_emails:
                                        email = found_emails[0]

                                        # LE TEST CRUCIAL ANTI-DOUBLON EST ICI
                                        if email in existing_emails:
                                            continue

                                        # Si on arrive ici, c'est un vrai nouveau
                                        lines = text.split("\n")
                                        name = lines[0]
                                        for line in lines:
                                            if len(line) > 3 and "http" not in line:
                                                name = line.replace("Stream ", "").strip()
                                                break

                                        print(f"      💰 LEAD : {name} -> {email}")

                                        leads_session.append({
                                            "name": name,
                                            "email": email,
                                            "city": ville,
                                            "genre": genre,
                                            "source": "SoundCloud" # Pense à changer ça quand tu feras FB
                                        })
                                        existing_emails.add(email)

                                except:
                                    continue

                            # Page suivante
                            try:
                                next_btn = driver.find_element(By.ID, "pnnext")
                                driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                                random_sleep(2, 4)
                                next_btn.click()
                                random_sleep(4, 7)
                            except:
                                break

                        except Exception as e:
                            print(f"⚠️ Erreur page : {e}")
                            break

                    # Sauvegarde à chaque changement de genre
                    if leads_session:
                        df = pd.DataFrame(leads_session)
                        if os.path.exists(CSV_FILE):
                            df_old = pd.read_csv(CSV_FILE)
                            df_final = pd.concat([df_old, df], ignore_index=True)
                        else:
                            df_final = df

                        df_final.drop_duplicates(subset=["email"], inplace=True)
                        df_final.to_csv(CSV_FILE, index=False)
                        leads_session = []
                        print("      💾 Sauvegardé.")

                except Exception as e:
                    print(f"❌ Erreur recherche : {e}")
                    driver.get("https://www.google.com")
                    random_sleep(5, 10)

                random_sleep(4, 8) # Pause entre genres

            # Fin de la ville
            mark_city_done(ville)
            print(f"✅ {ville} terminée.")
            random_sleep(10, 20) # Pause entre villes

    except Exception as e:
        print(f"❌ Erreur Critique : {e}")

    finally:
        print("🏁 Fin de mission.")
        driver.quit()

if __name__ == "__main__":
    main()
