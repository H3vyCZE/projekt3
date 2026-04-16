import sys
import csv
import requests
from bs4 import BeautifulSoup

def ziskej_html(url: str) -> str:
    """Stáhne HTML kód ze zadané URL adresy."""
    odpoved = requests.get(url)
    if odpoved.status_code == 200:
        return odpoved.text
    else:
        print(f"Chyba při stahování. Kód chyby: {odpoved.status_code}")
        sys.exit()

def ziskej_obce(html_kod: str) -> list:
    """Ze staženého HTML vytáhne kódy, názvy a odkazy obcí."""
    soup = BeautifulSoup(html_kod, "html.parser")
    obce = []
    radky = soup.find_all("tr")
    
    for radek in radky:
        bunka_cislo = radek.find("td", class_="cislo")
        bunka_nazev = radek.find("td", class_="overflow_name")
        if bunka_cislo and bunka_nazev:
            kod = bunka_cislo.text.strip()
            nazev = bunka_nazev.text.strip()
            odkaz_tag = bunka_cislo.find("a")
            if odkaz_tag:
                kompletni_odkaz = "https://volby.cz/pls/ps2017nss/" + odkaz_tag["href"]
                obce.append({"kod": kod, "nazev": nazev, "odkaz": kompletni_odkaz})
    return obce

def zpracuj_detail_obce(url_obce: str) -> tuple:
    """Z detailu obce vytáhne počty voličů a hlasy pro strany."""
    html_kod = ziskej_html(url_obce)
    soup = BeautifulSoup(html_kod, "html.parser")
    
    volici = soup.find("td", headers="sa2").text.replace('\xa0', '')
    obalky = soup.find("td", headers="sa3").text.replace('\xa0', '')
    platne = soup.find("td", headers="sa6").text.replace('\xa0', '')
    
    strany_bunky = soup.find_all("td", class_="overflow_name")
    hlasy_bunky = soup.find_all("td", headers=["t1sa2 t1sb3", "t2sa2 t2sb3"])
    
    hlasy_pro_strany = {}
    for strana, hlas in zip(strany_bunky, hlasy_bunky):
        nazev_strany = strana.text.strip()
        pocet_hlasu = hlas.text.replace('\xa0', '')
        hlasy_pro_strany[nazev_strany] = pocet_hlasu
        
    return volici, obalky, platne, hlasy_pro_strany

def main() -> None:
    """Hlavní řídící funkce programu."""
    if len(sys.argv) != 3:
        print("Chyba: Zadej přesně 2 argumenty: <odkaz_na_stranku> <jmeno_souboru.csv>")
        sys.exit()
        
    url = sys.argv[1]
    nazev_souboru = sys.argv[2]
    
    print(f"STAHUJI DATA Z URL: {url}")
    html_hlavni = ziskej_html(url)
    seznam_obci = ziskej_obce(html_hlavni)
    print(f"Nalezeno {len(seznam_obci)} obcí. Začínám stahovat a zapisovat do CSV...")
    
    # 1. Zjistíme názvy stran z první obce, abychom mohli vytvořit hlavičku tabulky
    _, _, _, hlasy_prvni_obec = zpracuj_detail_obce(seznam_obci[0]["odkaz"])
    nazvy_stran = list(hlasy_prvni_obec.keys())
    
    # 2. Otevřeme CSV soubor a jdeme do něj zapisovat
    # encoding="utf-8" je klíčové, aby se nám nerozbila česká diakritika
    with open(nazev_souboru, mode="w", newline="", encoding="utf-8") as soubor:
        zapisovac = csv.writer(soubor)
        
        # Zápis prvního řádku (hlavičky)
        hlavicka = ["code", "location", "registered", "envelopes", "valid"] + nazvy_stran
        zapisovac.writerow(hlavicka)
        
        # 3. Zpracování všech obcí (jednu po druhé)
        for obec in seznam_obci:
            print(f"Stahuji obec: {obec['nazev']} ...")
            volici, obalky, platne, hlasy = zpracuj_detail_obce(obec["odkaz"])
            
            # Vytvoříme řádek dat pro aktuální obec
            radek = [obec["kod"], obec["nazev"], volici, obalky, platne]
            
            # Přidáme hlasy pro strany přesně v tom pořadí, jak jsou v hlavičce
            for strana in nazvy_stran:
                radek.append(hlasy.get(strana, 0))
                
            # Zapíšeme řádek do souboru
            zapisovac.writerow(radek)
            
    print(f"\nHOTOVO! Všechna data byla úspěšně uložena do souboru: {nazev_souboru}")

if __name__ == "__main__":
    main()