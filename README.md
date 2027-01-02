# ARSS pro Linux

ARSS je přístupná čtečka RSS a Atom kanálů s přehrávačem podcastů,
televizním programem pro 27 zemí a českým rozhlasovým programem.
Články otevírá ve výchozím prohlížeči a epizody přehrává přímo v aplikaci.
Používá Python 3, PyGObject, GTK 4, libadwaitu a GStreamer.

## Novinky v ARSS 1.9.1

- Na kartách RSS a Podcasty se změnilo rozložení. Prvním stiskem `Tab`
  přejdete rovnou do seznamu odběrů. Filtr je ve výchozím nastavení pod seznamem.
- K českému televiznímu programu přibylo 260 stanic z dalších 26 zemí.
  Na kartě TV program (`Alt+3`) vyberte zemi. ARSS si pro každou zemi
  pamatuje poslední zvolenou stanici.
- Klávesou `Backspace` se z podrobností vrátíte na stejný pořad.
  Ze seznamu pořadů se vrátíte k výběru stanice a data.

[Stáhnout ARSS 1.9.1 pro Fedoru 44, Fedoru 45 a Sona Linux](https://github.com/vlcekapps/arss-linux/releases/tag/v1.9.1)

## Současný stav

Port zachovává kompatibilní soubory `readFeeds.opml` a `podcasts.opml`, bezpečné
limity síťových odpovědí a OPML, české i anglické rozhraní, lokální RSS katalog,
podcastové katalogy, TV/rozhlasový program, interní přehrávač a oznámení nových
položek. Uživatelská data jsou v
`$XDG_DATA_HOME/arss`, nastavení v `$XDG_CONFIG_HOME/arss` a omezené checkpointy
automatických kontrol v `$XDG_STATE_HOME/arss`.

## Televizní program podle země

Na kartě **TV program** (`Alt+3`) vyberte televizi a pak tlačítkem **Země**
otevřete nabídku zemí. V češtině začínáte Českou republikou, v angličtině Spojeným
královstvím. ARSS si zapamatuje změnu země i poslední vybranou stanici
pro každou zemi. Při změně země se smaže text filtru. U rozhlasu se
nabídka zemí nezobrazuje.

Tlačítka **Země** a **Stanice** uvádějí aktuální hodnotu. Mezerníkem
nebo Enterem otevřete nabídku rovnou na této položce. Šipkami procházejte
názvy, klávesami Home a End přejděte na začátek nebo konec. Enter nebo
mezerník volbu potvrdí. Escape zavře nabídku beze změny.

Český program zachovává původní katalog a pražský čas. Pro dalších
26 zemí je k dispozici vždy deset stanic. Jde o výběr podle dostupnosti
programu. Názvy pořadů a popisy zůstávají v jazyce zdroje.

- V Evropě lze vybrat Francii, Irsko, Itálii, Německo, Nizozemí,
  Polsko, Portugalsko, Spojené království, Španělsko a Švédsko.
- V Americe jsou dostupné Argentina, Brazílie, Chile, Kanada, Mexiko a Spojené státy.
- V Asii jsou dostupné Indie, Indonésie, Japonsko, Jižní Korea, Singapur a Turecko.
- Dále lze vybrat Austrálii, Egypt, Jihoafrickou republiku a Nový Zéland.

U zahraničních stanic zadávejte datum podle **místního času počítače**.
V tomto čase se zobrazují i pořady, včetně těch, které začaly před půlnocí.
Po volbě **Zobrazit program** stáhne ARSS přes HTTPS soubor XMLTV pro
vybranou zemi z [Open-EPG](https://www.open-epg.com/app/guides.php).
Pro USA může mít soubor přes 40 MB. Nabídka termínů se podle stanice liší.
Pokud den nemá program, zkuste dnešní datum.

V souladu s [doporučením zdroje](https://www.open-epg.com/app/page.php?p=faq)
se po úspěšném načtení používají po zbytek dne uložená data. Do
`$XDG_CACHE_HOME/arss/open-epg` (obvykle `~/.cache/arss/open-epg`) se ukládají
jen programy deseti vybraných stanic. Při výpadku připojení lze využít
i starší data, pokud obsahují pořady pro požadované datum.

## České zdroje

Program stanic Nova Sport 3 až 6 a Oneplay Sport 1 až 4 načítá ARSS
ze služby TV Seznam. Pokud služba nevrátí použitelný program, ARSS
zkusí původní zdroj SMS.cz. Volba stanice se ukládá zvlášť pro televizi
a rozhlas. Když smažete vyhledávací dotaz bez potvrzení jiné stanice,
vrátíte se na poslední zvolenou stanici. Rádio Melody a Rádio ROCK
najdete i podle původních názvů Jemne Melodie a Rádio Anténa Rock.

Zvukovou signalizaci oznámení vybírá GNOME podle systémového nastavení. ARSS
nepřibaluje ani samostatně nepřehrává vlastní zvuky oznámení.

Bez výslovného zapnutí běží automatické kontroly pouze po dobu otevřené
aplikace. Volitelné kontroly po jejím ukončení používají uživatelské systemd
timery popsané níže; instalace balíčku je sama nikdy nezapne.

## Všechny články a epizody

Od dvou přidaných RSS kanálů se na začátku seznamu objeví položka **Vše**.
Totéž platí nezávisle pro dva a více podcastů. Otevře nejnovější položky,
které právě poskytují všechny přidané feedy (nejde o archiv starších položek).
Každý řádek uvádí název, zdroj a datum; chybějící datum je výslovně označeno.
To platí i při vypnutém zobrazování dat v jednotlivých kanálech.

V okně Vše je ovladač řazení: výchozí datum od nejnovějších, nebo abecední
skupiny podle zdroje a uvnitř nich opět nejnovější položky. Nastavení se ukládá
zvlášť pro RSS a podcasty. Změna řazení znovu nestahuje feedy, nezahájí
přehrávání a nepřesune fokus z ovladače řazení. Články se otevírají v prohlížeči,
epizody v interním přehrávači s původním názvem podcastu.

Vše je pouze pohled, nikdy se neexportuje do OPML, nenabízí přejmenování ani
smazání a nezavádí další automatické kontroly. Filtr seznamu jej zobrazí při
prázdném dotazu nebo při shodě s názvem Vše/All; vždy obsahuje všechny zdroje,
nikoli pouze zdroje odpovídající filtru. Selhání některého feedu nepřekryje
úspěšné výsledky: stav vypíše nedostupné zdroje a nabídne nové načtení.

## Spuštění na Fedoře

Na Fedoře nainstalujte runtime prostředí z distribuce. GTK, libadwaita,
PyGObject a GStreamer jsou systémové komponenty; neinstalujte je do projektu
pomocí `pip`.

```bash
sudo dnf install \
  python3 python3-gobject python3-requests gtk4 libadwaita gobject-introspection \
  gstreamer1 gstreamer1-plugins-base gstreamer1-plugins-good \
  gstreamer1-plugins-bad-free gstreamer1-plugins-ugly-free
```

Aplikaci lze spustit přímo ze zdrojového stromu:

```bash
git clone https://github.com/vlcekapps/arss-linux.git
cd arss-linux
./run.sh
```

Vyžaduje Python 3.11+, PyGObject 3.48+, GTK 4.20+, libadwaita 1.7+,
Requests 2.31+ a GStreamer s prvkem `playbin` nebo `playbin3`.

Vyhledávání kombinuje veřejné bezklíčové hledání Podcast Indexu a regionální
Apple Podcasts stejně jako Android aplikace. Pokud prostředí obsahuje oba údaje
`PODCAST_INDEX_KEY` a `PODCAST_INDEX_SECRET`, ARSS místo veřejného kompatibilního
endpointu použije současné podepsané API Podcast Indexu. Tyto přístupové údaje
neukládejte do repozitáře.

## Instalace desktopové aplikace

Úplná instalace včetně spouštěče, ikony, položky v nabídce aplikací a AppStream
metadat používá Meson. Pro instalaci jen pro aktuálního uživatele není potřeba
oprávnění správce:

```bash
sudo dnf install meson
cd arss-linux
meson setup _build --prefix="$HOME/.local"
meson install -C _build
```

Spouštěč se nainstaluje jako `$HOME/.local/bin/arss`. Pokud tento adresář není
v `PATH`, lze aplikaci poprvé spustit úplnou cestou. Příkaz `pip install .`
instaluje pouze modul a konzolový spouštěč; desktopová metadata proto nenahrazuje
instalaci přes Meson. Meson při konfiguraci ověří verze Pythonu, GTK,
libadwaity, PyGObjectu a Requests i dostupnost přehrávače GStreamer.

## Volitelné kontroly na pozadí

První podporované prostředí je Fedora Workstation s GNOME Shell a
uživatelským systemd. Po instalaci přes Meson nebo RPM lze kontroly po ukončení
aplikace výslovně zapnout v Nastavení. ARSS vytvoří soukromé drop-in rozvrhy v
`$XDG_CONFIG_HOME/systemd/user`, zapne pouze timer druhu s nenulovým intervalem
a ponechá RSS a podcasty zcela nezávislé. Při volbě Ručně je odpovídající timer
vypnutý.

Timery používají `Persistent=true`, takže uživatelský systemd po novém
přihlášení nebo restartu zachytí zmeškanou kontrolu. ARSS automaticky
nezapíná systemd lingering, a proto po úplném odhlášení závisí běh na
nastavení uživatelského systemd daného počítače. Stav lze ověřit bez jeho
změny:

```bash
systemctl --user list-timers 'arss-monitor@*.timer'
```

Jednorázové služby spouštějí interní headless příkaz
`arss --background-check rss` nebo `podcast`. Příkaz před sítí znovu ověří
uložený opt-in, interval, poslední dokončení a mezprocesní zámek. Při vypnutí
systemd pošle běžící službě `SIGTERM`; klient uzavře aktivní odpověď a
nedokončený běh neposune checkpoint ani čas poslední kontroly. Kliknutí na
oznámení nadále aktivuje běžnou grafickou aplikaci přes D-Bus.

## Sona Linux

Ve Správci Sony vyhledejte ARSS nebo v terminálu spusťte `sona add arss`.
Správce nabídne verzi schválenou v katalogu Sony. Ta se může lišit od
nejnovějšího vydání na GitHubu. Pro samostatnou instalaci do uživatelského
profilu Nix použijte [návod pro Sonu](https://github.com/vlcekapps/arss-linux/blob/sona/packaging/sona/README.md).

Před přechodem na novou verzi zavřete ARSS pomocí `Ctrl+Q`.
Pro zkoušku zahraničního programu zvolte Spojené království, do pole
Hledat stanici napište `BBC 2` a otevřete dnešní program BBC Two.

## RPM pro Fedoru 44 a 45

Fedora 44 používá Python 3.14 a Fedora 45 Python 3.15. I balíček
`noarch` ukládá moduly do adresáře konkrétní verze Pythonu. Pro Fedoru
44 proto vyberte soubor s `.fc44.` v názvu a pro Fedoru 45 soubor
s `.fc45.`. V adresáři se staženým balíčkem nejprve porovnejte jeho
SHA-256 s údajem od autora. Například pro Fedoru 45 použijte

```bash
sha256sum arss-1.9.1-1.fc45.noarch.rpm
sudo dnf install ./arss-1.9.1-1.fc45.noarch.rpm
```

Místně sestavené balíčky ARSS jsou bez podpisu. Na Fedoře 45 příkaz
`rpm -U` ve výchozím nastavení vyžaduje podpis. Pokud vaše instalace
vyžaduje podpis i pro místní balíčky v DNF, použijte balíček podepsaný
klíčem, kterému důvěřujete.

### Sestavení obou vydání

Pro každou Fedoru spusťte následující příkazy v samostatném prostředí
daného vydání nad stejnou revizí ARSS. Po instalaci závislostí už
sestavení přístup k síti nepotřebuje.

```bash
sudo dnf install \
  git-core rpm-build redhat-rpm-config systemd-rpm-macros systemd tar gzip findutils \
  meson ninja-build python3-devel python3-setuptools python3-gobject \
  python3-requests gtk4 libadwaita gobject-introspection appstream desktop-file-utils \
  gstreamer1 gstreamer1-plugins-base gstreamer1-plugins-good \
  gstreamer1-plugins-bad-free gstreamer1-plugins-ugly-free
cd arss-linux
./tools/build-rpm.sh
```

Výsledky jsou v `dist/rpm`. Skript nejprve zkontroluje, že se shoduje verze
v Mesonu, Python balíčku, `pyproject.toml`, AppStream metadatech a RPM specu,
potom vytvoří normalizovaný zdrojový archiv v dočasném adresáři pod
`/tmp`, spustí deterministické jednotkové testy a validaci metadat a nakonec
sestaví binární RPM i SRPM. Normalizovaný archiv `arss-VERZE.tar.gz` uloží
k balíčkům, takže je možné samostatně ověřit jeho kontrolní součet.

Obě binární RPM zkopírujte do společného adresáře `dist/rpm`.
Na jedné z Fedor pak ověřte čísla vydání, závislosti a cesty k modulům
Pythonu. Kontrola vypíše také SHA-256 obou balíčků.

```bash
./tools/check-fedora-rpms.sh
```

Výchozí číslo vydání RPM určuje `arss_release` v `packaging/arss.spec`.
Pro jednorázovou změnu použijte při sestavení i kontrole stejnou
hodnotu proměnné `ARSS_RPM_RELEASE`. Například pro vydání 3 spusťte

```bash
ARSS_RPM_RELEASE=3 ./tools/build-rpm.sh
```

Jiné umístění výsledků lze pro oba skripty zvolit pomocí `ARSS_RPM_OUTPUT`.
Výchozí `SOURCE_DATE_EPOCH` odpovídá datu vydání verze 1.9.1. Při změně verze
jej aktualizujte spolu s datem vydání. Normalizovaný zdrojový archiv lze
porovnat mezi sestaveními. Výsledná RPM mají vlastní kontrolní součty.

## Testy

```bash
cd arss-linux
python3 -m unittest discover -s tests -v
```

Současná automatická sada je deterministická a nepřistupuje k síti. Samostatné
živé testy prvotních feedů a podcastových katalogů lze spustit pouze výslovně:

```bash
ARSS_RUN_LIVE_TESTS=1 python3 -m unittest discover -s live_tests -v
```

Tyto testy nejsou součástí běžné sady ani RPM `%check`. V grafické uživatelské
relaci lze navíc spustit `python3 tools/gui_smoke.py` a
`python3 tools/large_text_smoke.py` (22 pt, angličtina i čeština, šířka 320 px)
a `python3 tools/accessibility_smoke.py`. Před vydáním je nutné celé rozhraní
projít s Orkou, klávesnicí a ve světlém i tmavém motivu.

Na Fedoře 44 i 45 spouští GitHub Actions stejné tři automatické GUI kontroly v izolovaném Xvfb a
D-Bus/AT-SPI sezení pomocí `tools/run-headless-smoke.sh`; nenahrazují závěrečnou
ruční kontrolu s Orkou, ale před sestavením RPM ověří skutečný accessibility
strom, ovládání, české i anglické rozložení a zvětšený text.

## Společný kontrakt platforem

Český katalog televizních a rozhlasových stanic je součástí společného kontraktu.
Výběr zahraničních stanic pro Linux je samostatně v `arss/data/world_tv.json`.
Linux načítá ověřenou vendored kopii jazykově neutrálního ARSS Contractu,
zachovává stabilní ID napříč platformami a při prvním použití bezpečně migruje
starší providerová ID. Aktualizační nástroj nepoužívá submoduly ani síť a
plánovaný workflow pouze otevře kontrolovatelný pull request. Podrobný postup a
formát locku popisuje `docs/contract.md`.

## Přístupnost

Implementace je kontrolována proti vznikajícímu
[Linux Accessibility Development Guide](https://gitlab.gnome.org/Community/linux-a11y-dev-guide)
(auditovaný commit `a477501d3f97ffa1465a81c4a86508ce9af4ff38` z 30. července
2026).
Vznikající guide zatím nemá samostatnou kapitolu pro seznamy GTK; kontrakt
obsahových seznamů proto navíc vychází z oficiální dokumentace
[`Gtk.ListView`](https://docs.gtk.org/gtk4/class.ListView.html) a
[`Gtk.ListTabBehavior`](https://docs.gtk.org/gtk4/enum.ListTabBehavior.html).
Na kartě RSS (`Alt+1`) nebo Podcasty (`Alt+2`) přejdete prvním stiskem
`Tab` přímo do seznamu odběrů. Pokud zatím žádné nemáte, dostanete se
na tlačítko Možnosti pro přidání odběru. Pokud filtr nenajde žádnou shodu,
přejdete do pole filtru. U nových instalací je filtr pod seznamem.
V Nastavení ho můžete přesunout nad seznam. První stisk `Tab` stále vede
do seznamu.

Šipky mění položku, Enter ji aktivuje a Tab projde jejími vedlejšími akcemi.
Při posouvání seznamu zůstává fokus na položce, na kterou jste došli
klávesnicí. Ukazatel myši může zůstat nad seznamem. Jedním kliknutím
stále otevřete položku pod ukazatelem.
V seznamu článků nebo epizod vás `Backspace` vrátí na původní RSS kanál
nebo podcast. Další stisk přesune fokus na kartu RSS nebo Podcasty.

V televizním i rozhlasovém programu vás `Backspace` z detailu vrátí
na stejný pořad. Ze seznamu pořadů se tak vrátíte k výběru stanice a data.
Podržení klávesy provede jen jeden krok. V textových polích `Backspace`
dál maže znaky.

GTK 4.20 je minimem mimo jiné proto, že od této verze standardní
`Gtk.DropDown` u volby média zpřístupňuje čtečce vybranou hodnotu.
Země a stanice používají `Gtk.MenuButton` s pojmenovanými položkami nabídky.
Šipky přesouvají pouze fokus, takže čtečka při procházení nedostává opakovaná
hlášení o změně výběru. Pole **Hledat stanici** filtruje nabídku podle
názvů a aliasů. Zadejte třeba `nova spo` a Tabem přejděte na tlačítko Stanice.

- pouze standardní GTK ovládací prvky a explicitní role AT-SPI;
- viditelné textové akce, žádná funkce dostupná jen gestem nebo ikonou;
- sémantické nadpisy, propojené popisky formulářů a oznamované stavy;
- přepínač kontrol na pozadí nemá matoucí mnemoniku; ovládá se standardně
  Tabem, mezerníkem a Enterem;
- nativní posuvník hlasitosti 0–100 %, ovladatelný šipkami, Home a End;
- samostatné informace v detailu pořadu a prázdné RSS/podcastové stavy jsou
  jedním vybratelným textovým zastavením na Tab;
- jeden fokusovatelný a aktivovatelný `LIST_ITEM` pro zdroj, článek, epizodu, výsledek katalogu a pořad;
- `Nahoru`/`Dolů`, `Home`/`End` a `Page Up`/`Page Down` navigují uvnitř seznamu, `Enter` položku otevře;
- `Tab` navštíví jen aktuální řádek a skutečné sekundární akce, potom seznam opustí;
- klávesové přepínání hlavních karet pomocí `Alt+1` až `Alt+4`;
- minimální výška interaktivních prvků 48 px a rozložení odolné vůči velkému písmu.

## Licence

ARSS je svobodný software vydaný pod licencí GNU General Public License,
verze 3 nebo kterákoli pozdější. Přibalený katalog doporučených RSS zdrojů je
samostatně poskytován pod CC0 1.0, jak uvádí
`arss/data/rss_directory_NOTICE.txt`. Vendored kopie společného ARSS Contractu
je poskytována pod licencí MIT; její úplné znění zůstává v
`arss/data/contract/LICENSE`. Původ a CC0 licenci kanonického RSS katalogu
uvádí také `arss/data/contract/THIRD_PARTY_NOTICES.md`.
