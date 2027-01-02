# ARSS 1.9.1 pro Sona Linux

Na kartách RSS a Podcasty se změnilo rozložení. První stisk Tab vás z karty
přesune do seznamu odběrů. Pokud zatím žádné nemáte, dostanete se na
tlačítko Možnosti. V Nastavení můžete přesunout filtr nad seznam.

Na kartě TV program (Alt+3) zvolte Televize a otevřete nabídku Země.
K českému programu přibylo 260 stanic z dalších 26 zemí. ARSS si pro každou
zemi pamatuje poslední zvolenou stanici. V nabídkách Země a Stanice procházejte
položky šipkami, volbu potvrďte Enterem nebo mezerníkem. Escape nabídku zavře
beze změny. Ze zobrazených podrobností vás Backspace vrátí na stejný pořad.
Dalším stiskem se vrátíte k výběru stanice a data.

## Instalace ze Správce Sony

ARSS je v katalogu Sony. Ve Správci Sony otevřete nabídku Get Software
a vyhledejte ARSS. V terminálu můžete použít příkaz `sona add arss`.
Verze v katalogu se může do schválení aktualizace lišit od vydání
na GitHubu. Pokud už máte ARSS ze Správce Sony, stačí po schválení
běžná aktualizace. Pro odebrání použijte Správce Sony nebo `sona remove arss`.

## Samostatná instalace verze 1.9.1 do profilu Nix

Tento postup použijte, pokud chcete právě verzi 1.9.1 a ARSS ještě
nemáte. Pokud už ARSS používáte, přečtěte si nejprve oddíl o aktualizaci.

Stáhněte si [arss-sona.patch](https://github.com/vlcekapps/arss-linux/releases/download/v1.9.1/arss-sona.patch)
a [SHA256SUMS](https://github.com/vlcekapps/arss-linux/releases/download/v1.9.1/SHA256SUMS)
do nové prázdné složky. V ní spusťte

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

Pokračujte, jen když u souboru `arss-sona.patch` vidíte `OK`.
Následující příkazy stáhnou zdrojové soubory Sony, nastaví katalog
na ARSS z revize `c04e0db0c7e9182dfb738c3122232f5e261bc76b` a přidají
aplikaci do vašeho uživatelského profilu. Hlášení o místních změnách
v Gitu po použití patche je v tomto případě očekávané.

```sh
git clone https://github.com/sona-linux/Sona.git arss-sona
cd arss-sona
git switch --detach fa32fc7438656523cc9cb35d79414f171b57a8ba
git apply --index ../arss-sona.patch
nix build --no-link .#lib.teamPrograms.arss
nix profile add .#lib.teamPrograms.arss
```

Složku `arss-sona` ponechte na místě pro další aktualizace.
Program spusťte příkazem `arss`. Pro odebrání z účtu použijte
`nix profile remove arss`. Vaše odběry a nastavení zůstanou uložené.

## Aktualizace samostatné instalace

Příkazem `nix profile list` zjistěte, odkud se ARSS načítá. Pokud původní
složka už obsahuje katalog pro 1.9.1, zavřete ARSS pomocí Ctrl+Q a spusťte
`nix profile upgrade arss`. Vypíše-li příkaz jen málo informací, ověřte
výsledek pomocí `readlink -f "$(command -v arss)"`. Cesta má končit na
`-arss-1.9.1/bin/arss`.

Příkaz pro aktualizaci nestáhne novější katalog do místní složky. Pokud
tam máte starší úpravu, ponechte ji beze změny. V nové složce projděte
postup samostatné instalace až po `git apply`. Místo posledních dvou
příkazů sestavte a vyzkoušejte novou verzi. Nejprve ukončete původní
ARSS klávesami Ctrl+Q. Obě verze používají stejné odběry a nastavení.

```sh
nix build .#lib.teamPrograms.arss
./result/bin/arss
```

Po úspěšném vyzkoušení zavřete ARSS a ve stejné složce nahraďte
původní položku v uživatelském profilu.

```sh
nix profile remove arss
nix profile add .#lib.teamPrograms.arss
```
