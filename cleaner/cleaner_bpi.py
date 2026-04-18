import pandas as pd
import requests
from bs4 import BeautifulSoup
import time

# ==========================================
# ⚙️ CONFIGURATION DU CLEANER
# ==========================================
CSV_INPUT = "dealflow_agoranov_idf.csv" # Le fichier généré par ton scraper
CSV_OUTPUT = "dealflow_FINAL_ready_for_pitch.csv"
# ==========================================

def main():
    print("🧹 Lancement du grand nettoyage Anti-BPI...")

    try:
        df = pd.read_csv(CSV_INPUT)
    except FileNotFoundError:
        print(f"⚠️ Fichier {CSV_INPUT} introuvable ! Lance d'abord le scraper.")
        return

    startups_valides = []

    # On boucle sur chaque ligne du CSV
    # On boucle sur chaque ligne du CSV
    for index, row in df.iterrows():
        nom = row.get('Startup', 'Inconnue')
        url = row.get('Site_Web', 'Pas de site')

        print(f"🔍 Audit de : {nom}...")

        if pd.isna(url) or url == "Pas de site":
            print(f"   ❌ Rejetée : Pas de site web renseigné.")
            continue

        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            response = requests.get(url, headers=headers, timeout=8)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')

                bpi_detecte = False

                # 1. Vérification du texte brut
                texte_page = soup.get_text().lower()
                if "bpi" in texte_page or "bpifrance" in texte_page:
                    bpi_detecte = True
                    print(f"   ⚠️ Rejetée : Mention de BPI dans le texte.")

                # 2. Vérification des LOGOS (balises <img>)
                if not bpi_detecte:
                    for img in soup.find_all('img'):
                        src = img.get('src', '').lower()
                        alt = img.get('alt', '').lower()
                        # Si le nom du fichier image ou sa description contient bpi
                        if "bpi" in src or "bpifrance" in src or "bpi" in alt or "bpifrance" in alt:
                            bpi_detecte = True
                            print(f"   ⚠️ Rejetée : Logo BPI détecté dans une image (src ou alt).")
                            break # On arrête de chercher, on l'a grillée

                # 3. Vérification des LIENS (balises <a>)
                if not bpi_detecte:
                    for a in soup.find_all('a'):
                        href = a.get('href', '').lower()
                        if "bpifrance" in href or "bpi.fr" in href:
                            bpi_detecte = True
                            print(f"   ⚠️ Rejetée : Lien sortant vers le site de Bpifrance détecté.")
                            break

                # Bilan final pour cette start-up
                if not bpi_detecte:
                    print(f"   ✅ Validée : 100% vierge de BPI (Texte, Logos et Liens clean).")
                    startups_valides.append(row)

            else:
                print(f"   ❌ Rejetée : Le lien est cassé (Erreur {response.status_code}).")

        except requests.exceptions.RequestException as e:
            print(f"   ❌ Rejetée : Impossible de charger le site (Erreur réseau/Timeout).")

        time.sleep(1)

    # 3. Sauvegarde des pépites finales
    df_clean = pd.DataFrame(startups_valides)

    if not df_clean.empty:
        df_clean.to_csv(CSV_OUTPUT, index=False)
        print(f"\n🏁 Nettoyage terminé ! {len(df_clean)} startups parfaites prêtes à être pitchées dans {CSV_OUTPUT}.")
    else:
        print("\n😱 Mince, toutes les startups ont été éliminées par les filtres !")

if __name__ == "__main__":
    main()
