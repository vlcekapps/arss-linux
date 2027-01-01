# ARSS 1.8.2 pro Sonu

V seznamu RSS kanálů i podcastů nyní najdete položku Vše, jakmile přidáte
alespoň dva odběry daného typu. Články a epizody můžete řadit podle data
nebo zdroje. Každá karta si pamatuje vlastní řazení. Když řazení změníte,
v seznamu se znovu dostanete ke stejné položce.

Stanice lze vyhledat také podle dalších názvů. ARSS si pamatuje výběr
stanice i při změně jejího názvu. Při importu podcastů z OPML zachovává
vlastní názvy odběrů.

## Nová instalace do vlastního účtu

Stáhněte si [arss-sona.patch](https://github.com/vlcekapps/arss-linux/releases/download/v1.8.2/arss-sona.patch)
a [SHA256SUMS](https://github.com/vlcekapps/arss-linux/releases/download/v1.8.2/SHA256SUMS)
do nové prázdné složky. V ní spusťte

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

Pokračujte, jen když u souboru `arss-sona.patch` vidíte `OK`.
Následující příkazy stáhnou zdrojové soubory Sony a přidají do nich
recept na sestavení ARSS z revize `b98d64bf957aa55ed5d1fce71c988adba19049f5`.
Příkaz `git apply --index` zajistí, že Nix uvidí i nový soubor receptu.

```sh
git clone https://github.com/sona-linux/Sona.git arss-sona
cd arss-sona
git switch --detach 7ce9d426c13dd6cbe9f38eaac22ff5b5be665b15
git apply --index ../arss-sona.patch
nix build --no-link .#lib.teamPrograms.arss
nix profile add .#lib.teamPrograms.arss
```

Složku `arss-sona` ponechte na místě pro další aktualizace.
Program spusťte příkazem `arss`. Pro odebrání z účtu použijte
`nix profile remove arss`. Vaše odběry a nastavení zůstanou uložené.

## Aktualizace místní instalace

Pokud jste si už ARSS přidali přes Nix, ověřte příkazem `nix profile list`,
odkud se načítá. Jakmile původní místní složka `arss-sona` obsahuje recept
a katalog pro verzi 1.8.2, zavřete ARSS a spusťte `nix profile upgrade arss`.
Samotný příkaz nestáhne novější recept do místní složky. Pokud máte ve složce
starou úpravu, nepoužívejte na ni další patch. Nové sestavení lze vyzkoušet
v jiné složce podle předchozího postupu. Poslední dva příkazy nahraďte těmito

```sh
nix build .#lib.teamPrograms.arss
./result/bin/arss
```

Takto spuštěná verze používá vaše běžné odběry a nastavení.

## Pohyb v seznamu

Šipkami nahoru a dolů přejdete na sousední položku. Můžete je i podržet.
Ukazatel myši může zůstat nad seznamem. Po uvolnění šipky má odečítač
přečíst název položky, na které jste zastavili. Enter ji otevře.
V seznamu článků přejdete Tabem na tlačítko Informace k danému článku.
Shift+Tab vás vrátí na jeho název.

## Návrat v RSS a podcastech

Na kartě RSS (Alt+1) nebo Podcasty (Alt+2) otevřete odběr Enterem.
Ze seznamu článků nebo epizod se klávesou Backspace vrátíte ke stejnému
odběru. Dalším stiskem se přesunete na příslušnou kartu.
Když klávesu podržíte, návrat proběhne jednou při jejím uvolnění.
V textových polích Backspace dál maže znaky. Přehrávač má vlastní
tlačítko Zpět. Ovládání článku v prohlížeči určuje prohlížeč.

## Sportovní stanice

Na kartě televizního a rozhlasového programu (Alt+3) zvolte Nova Sport 4,
datum a tlačítko Zobrazit program. Enter otevře podrobnosti pořadu.
Pro Nova Sport 3 až 6 a Oneplay Sport 1 až 4 používá ARSS program
TV Seznam. Při výpadku zkusí původní zdroj SMS.cz. Výběr stanice
z předchozí verze zůstane zachovaný.

## Ověření programu ČT

Na kartě televizního a rozhlasového programu (Alt+3) zvolte ČT1
a dnešní datum. Během vysílání se má po otevření seznamu vybrat pořad
označený „Právě probíhá“. Pokud ČT uvádí zvukový popis, odečítač má
k dispozici také text „Komentováno pro nevidomé“.

## Příspěvek do Sony

Zařazení do oficiálního katalogu můžete sledovat v
[návrhu číslo 716](https://github.com/sona-linux/Sona/pull/716).
Tento návod popisuje místní instalaci do uživatelského účtu.
O přijetí rozhoduje tým Sony podle
[pravidel pro přispěvatele](https://github.com/sona-linux/Sona/blob/main/CONTRIBUTING.txt#L514).
