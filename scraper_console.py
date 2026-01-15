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

    try:
        # 1. Navigation
        driver.get("https://www.google.com/maps?hl=fr")
        time.sleep(3)

        # 2. Gestion Cookies (Méthode robuste : Texte + Clic JS)
        try:
            boutons = driver.find_elements(By.XPATH, "//*[contains(text(), 'refuser')]")
            if boutons:
                # On clique sur le dernier élément trouvé (souvent le bouton le plus visible)
                driver.execute_script("arguments[0].click();", boutons[-1])
                print("✅ Cookies refusés.")
                time.sleep(2)
            else:
                print("⚠️ Pas de bouton 'refuser' détecté (déjà accepté ou absent).")
        except Exception as e:
            print(f"⚠️ Erreur mineure cookies : {e}")

        # 3. Recherche (Méthode Name="q")
        try:
            search_box = driver.find_element(By.NAME, "q")
            search_box.send_keys("Bars Nantes")
            search_box.send_keys(Keys.ENTER)
            print("✅ Recherche lancée.")
            time.sleep(5) # Temps de chargement des résultats
        except Exception as e:
            print(f"❌ Erreur barre de recherche : {e}")
            return # On arrête si on ne peut pas chercher

        # 4. Scroll (Boucle pour charger plus de résultats)
        print("⬇️ Scrolling en cours...")
        try:
            feed = driver.find_element(By.CSS_SELECTOR, "div[role='feed']")
            for _ in range(5): # On scrolle 5 fois
                feed.send_keys(Keys.PAGE_DOWN)
                time.sleep(2)
        except Exception as e:
            print(f"⚠️ Impossible de scroller : {e}")

        # 5. Extraction
        results = []
        items = driver.find_elements(By.CLASS_NAME, "hfpxzc")
        print(f"📊 {len(items)} établissements trouvés.")

        for item in items:
            try:
                data = {
                    "name": item.get_attribute("aria-label"),
                    "maps_link": item.get_attribute("href")
                }
                if data["name"]:
                    results.append(data)
                    print(f"   -> {data['name']}")
            except:
                pass

        # 6. Sauvegarde CSV
        if results:
            df = pd.DataFrame(results)
            df.to_csv("bars_nantes.csv", index=False, encoding="utf-8-sig")
            print(f"🎉 Succès ! {len(results)} bars sauvegardés dans 'bars_nantes.csv'")
        else:
            print("❌ Aucun résultat à sauvegarder.")

    except Exception as e:
        print(f"❌ Erreur critique : {e}")

    finally:
        driver.quit()
        print("🤖 Robot éteint.")

if __name__ == "__main__":
    main()





