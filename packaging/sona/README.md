# ARSS 1.6.16 pro Sonu

Tato větev obsahuje ovládání klávesou Backspace v RSS a podcastech,
opravu programu ČT a návrh balíčku pro Sonu.
Soubor `arss-sona.patch` přidává do zdrojových souborů Sony položku
katalogu, postup sestavení a zprávu o nové aplikaci. Katalog odkazuje
na revizi ARSS `93a1fa6146f2cc3e0eb6ead51456e1e6979ff91e`.

## Instalace do vlastního účtu

Začněte v prázdné složce. Následující příkazy stáhnou obě části,
použijí ověřenou revizi Sony a sestaví samotný ARSS. Příkaz
`git apply --index` přidá do indexu Gitu i nový soubor s receptem.
Nix díky tomu najde všechny tři změny i před prvním commitem.

```sh
git clone --branch sona --single-branch https://github.com/vlcekapps/arss-linux.git
git clone https://github.com/sona-linux/Sona.git arss-sona
cd arss-sona
git switch -c add-arss 9c0b5fed7dbefdb772579b040b0b7013d53f94e8
git apply --index ../arss-linux/packaging/sona/arss-sona.patch
nix build --no-link .#lib.teamPrograms.arss
nix profile add .#lib.teamPrograms.arss
```

Složku `arss-sona` ponechte na místě pro další aktualizace.
Program spusťte příkazem `arss`. Pro odebrání z účtu použijte
`nix profile remove arss`. Vaše odběry a nastavení zůstanou uložené.

## Návrat v RSS a podcastech

Na kartě RSS (Alt+1) nebo Podcasty (Alt+2) otevřete odběr Enterem.
Ze seznamu článků nebo epizod se klávesou Backspace vrátíte ke stejnému
odběru. Dalším stiskem se přesunete na příslušnou kartu.
Když klávesu podržíte, návrat proběhne jednou při jejím uvolnění.
V textových polích Backspace dál maže znaky. Přehrávač má vlastní
tlačítko Zpět. Ovládání článku v prohlížeči určuje prohlížeč.

## Ověření programu ČT

Na kartě televizního a rozhlasového programu (Alt+3) zvolte ČT1
a dnešní datum. Během vysílání se má po otevření seznamu vybrat pořad
označený „Právě probíhá“. Pokud ČT uvádí zvukový popis, odečítač má
k dispozici také text „Komentováno pro nevidomé“.

## Příspěvek do Sony

Před odesláním vyjděte z aktuální větve `main` ve vlastní kopii Sony.
Zkontrolujte, že patch zachovává novější položky katalogu a novinky.
Po commitu spusťte ve složce Sony kontrolu podle části
[Adding your program to Sona](https://github.com/sona-linux/Sona/blob/main/CONTRIBUTING.txt).
O přijetí do oficiálního katalogu rozhoduje tým Sony.
