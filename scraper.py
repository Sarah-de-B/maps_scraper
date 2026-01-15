import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

def main():
    # --- Configuration ---
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    print("🚀 Démarrage du robot...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    # Liste finale des données
    final_results = []

    try:
        # ======================================================
        # PHASE 1 : RÉCUPÉRATION DE LA LISTE (DISCOVERY)
        # ======================================================
        print("--- PHASE 1 : RECHERCHE ---")
        driver.get("https://www.google.com/maps?hl=fr")
        time.sleep(3)

        # 1. Cookies
        try:
            boutons = driver.find_elements(By.XPATH, "//*[contains(text(), 'refuser')]")
            if boutons:
                driver.execute_script("arguments[0].click();", boutons[-1])
                print("✅ Cookies refusés.")
                time.sleep(2)
        except:
            pass

        # 2. Recherche
        try:
            search_box = driver.find_element(By.NAME, "q")
            search_box.send_keys("Bars Nantes")
            search_box.send_keys(Keys.ENTER)
            print("✅ Recherche lancée.")
            time.sleep(4)
        except Exception as e:
            print(f"❌ Erreur recherche : {e}")
            return

        # 3. Scroll
        print("⬇️ Scrolling...")
        try:
            feed = driver.find_element(By.CSS_SELECTOR, "div[role='feed']")
            for _ in range(5):
                feed.send_keys(Keys.PAGE_DOWN)
                time.sleep(2)
        except:
            pass

        # 4. Collecte des liens
        items = driver.find_elements(By.CLASS_NAME, "hfpxzc")
        links_to_visit = []

        for item in items:
            link = item.get_attribute("href")
            name = item.get_attribute("aria-label")
            if link and name:
                links_to_visit.append({"name": name, "url": link})

        print(f"📊 {len(links_to_visit)} établissements identifiés. Passage à l'enrichissement...")

        # ======================================================
        # PHASE 2 : ENRICHISSEMENT (VISITE DÉTAILLÉE)
        # ======================================================
        print("--- PHASE 2 : EXTRACTION DÉTAILS ---")

        for index, lead in enumerate(links_to_visit):
            print(f"[{index+1}/{len(links_to_visit)}] Analyse de : {lead['name']}...")

            try:
                # On va sur la page spécifique du bar
                driver.get(lead['url'])
                time.sleep(2) # On laisse charger les détails

                # A. Récupération du Téléphone
                # Google utilise souvent un attribut data-item-id qui commence par 'phone:'
                try:
                    phone_btn = driver.find_element(By.CSS_SELECTOR, "button[data-item-id^='phone:']")
                    lead['phone'] = phone_btn.get_attribute("aria-label").replace("Appeler : ", "").strip()
                except:
                    lead['phone'] = "Non renseigné"

                # B. Récupération du Site Web (ou Instagram)
                # Le bouton site web a souvent data-item-id="authority"
                try:
                    website_btn = driver.find_element(By.CSS_SELECTOR, "a[data-item-id='authority']")
                    website_url = website_btn.get_attribute("href")

                    lead['website'] = website_url

                    # Petite détection automatique si c'est un insta
                    if "instagram.com" in website_url:
                        lead['is_instagram'] = "OUI"
                    else:
                        lead['is_instagram'] = "NON"
                except:
                    lead['website'] = "Non renseigné"
                    lead['is_instagram'] = "NON"

                final_results.append(lead)

            except Exception as e:
                print(f"⚠️ Erreur sur {lead['name']}: {e}")

        # ======================================================
        # SAUVEGARDE
        # ======================================================
        if final_results:
            df = pd.DataFrame(final_results)
            # On réorganise les colonnes pour que ce soit propre
            cols = ["name", "phone", "website", "is_instagram", "url"]
            df = df[cols]

            df.to_csv("bars_nantes_complet.csv", index=False, encoding="utf-8-sig")
            print("------------------------------------------------")
            print(f"🎉 Terminé ! Fichier 'bars_nantes_complet.csv' généré.")
            print("------------------------------------------------")

    except Exception as e:
        print(f"❌ Erreur critique : {e}")

    finally:
        driver.quit()

if __name__ == "__main__":
    main()
