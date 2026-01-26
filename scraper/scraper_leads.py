import time
import re
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

def extract_emails(text):
    # Une expression régulière (Regex) pour trouver tout ce qui ressemble à un email
    return re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)

def main():
    # --- CONFIGURATION ---
    options = Options()
    # options.add_argument("--headless") # Je désactive le headless pour que tu voies Google (et passer les captchas si besoin)
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    leads = []

    try:
        # 1. On va sur Google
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

        # 2. On tape la recherche "Intelligente"
        # On cherche des profils SoundCloud de DJs techno avec une adresse gmail
        query = 'site:soundcloud.com "DJ" "booking" "@gmail.com"'

        search_box = driver.find_element(By.NAME, "q")
        search_box.send_keys(query)
        search_box.send_keys(Keys.ENTER)
        time.sleep(3)
# =================================================================
        # 🛑 ZONE D'INTERVENTION HUMAINE
        # =================================================================
        print("\n" + "="*50)
        print("🛑 PAUSE DE SÉCURITÉ")
        print("1. Regarde la fenêtre Chrome qui s'est ouverte.")
        print("2. Si tu vois un CAPTCHA (Puzzle) ou les COOKIES : Résous-les toi-même à la main.")
        print("3. Assure-toi d'être sur la page d'accueil de Google avec la barre de recherche vide.")
        input("👉 Une fois que c'est bon, appuie sur la touche [ENTRÉE] ici dans le terminal pour continuer...")
        print("="*50 + "\n")
        # =================================================================

        # 2. On tape la recherche
        print("🤖 Je reprends le contrôle...")
        # 3. On parcourt quelques pages de résultats
        for page in range(3): # On fait 3 pages pour l'exemple
            print(f"--- Page {page+1} ---")

            # On récupère tous les blocs de texte des résultats
            try:
                # On cible le conteneur principal 'rso' et on prend ses 'div' enfants directs
                results = driver.find_elements(By.XPATH, '//*[@id="rso"]/div')
            except:
                print("⚠️ Impossible de trouver le conteneur 'rso'.")
                results = []

            print(f"   👀 Je vois {len(results)} blocs potentiels.")
            for result in results:
                try:
                    text = result.text
                    # On ignore les blocs vides
                    if not text.strip():
                        continue
                        
                    found_emails = extract_emails(text)
                    
                    if found_emails:
                        email = found_emails[0]
                        
                        # Nettoyage du nom
                        lines = text.split("\n")
                        # On prend la ligne la plus longue ou la première qui n'est pas une url
                        name = lines[0]
                        for line in lines:
                            # Souvent le nom est en gros, donc on prend la première ligne significative
                            if len(line) > 3 and "http" not in line:
                                name = line.replace("Stream ", "").replace(" | Listen to...", "").strip()
                                break
                        
                        print(f"   🎯 BINGO ! Email trouvé : {email} (Artiste : {name})")
                        leads.append({"name": name, "email": email, "source": "SoundCloud"})
                except Exception as e:
                    # Parfois un élément devient "stale" (perdu), on passe au suivant
                    continue

            # Passage page suivante
            try:
                next_btn = driver.find_element(By.ID, "pnnext")
                driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                time.sleep(1)
                next_btn.click()
                time.sleep(4) 
            except:
                print("⚠️ Pas de bouton 'Suivant' ou fin des résultats.")
                break

        # 4. Sauvegarde
        if leads:
            df = pd.DataFrame(leads)
            df = df.drop_duplicates(subset=["email"])
            df.to_csv("leads_djs.csv", index=False)
            print(f"✅ {len(df)} emails sauvegardés dans 'leads_djs.csv'")
        else:
            print("❌ Aucun email trouvé. Google a peut-être changé l'affichage.")
        
    except Exception as e:
        print(f"❌ Erreur globale : {e}")
        
    finally:
        time.sleep(5)
        driver.quit()

if __name__ == "__main__":
    main()