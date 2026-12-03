# Signalų botas: JAV akcijos ir kripta → Telegram

**Naujausia:** skenuojama visa S&P 500 + Nasdaq 100 (~550 akcijų) ir ~60 kriptovaliutų; Telegram komandos; AI analizės; duomenys svetainei (investai → Signalai).

## Telegram komandos
| Komanda | Ką daro |
|---|---|
| `/check GRAB` arba tiesiog `GRAB` | Pilna analizė: balas, priežastys, rizikos, tikslas/stop, įmonės duomenys, analitikai, istorinė statistika |
| `/top` | 5 stipriausi šiandienos kandidatai |
| `/paper` | Treniruočių sąskaitos būklė |
| `/help` | Komandų sąrašas |

Atsakymas ateina per ~15 min. (botas tikrina žinutes kiekvieno paleidimo metu). Atsakoma tik tavo pokalbiui.

## Svetainė
Kas valandą botas sudeda reitingą, radarą, istorinę statistiką, treniruočių sąskaitą ir įvykius į `public/signals.enc.json`, užšifruotą `SITE_PASSWORD` slaptažodžiu (AES-GCM). Svetainė iššifruoja naršyklėje.

## Insideriai: oportunistiniai ir rutininiai
Jei insideris pateikė Form 4 tą patį mėnesį 3 ankstesnius metus iš eilės, jo pirkimas laikomas rutininiu (Cohen, Malloy, Pomorski, 2012) ir duoda tik +1 balą. Oportunistiniai (neįprasti) pirkimai duoda +2 arba +3.

Dalys, kurios dalinasi bendra atmintimi:
1. **Signalai** – akcijos ir kripta, kuriomis staiga pradedama neįprastai aktyviai prekiauti (žr. žemiau).
2. **Įmonių pranešimai** – kai įmonė kažką paskelbia ar pažada (supirkimas, prognozės pakėlimas, įsigijimas, FDA…). Žr. 5 skyrių.
3. **Insiderių pirkimai** – kai vadovai savo pinigais perka savo įmonės akcijas. Žr. 6 skyrių.
4. **Kilimas po ataskaitos** – kai įmonė smarkiai viršija prognozę ir kaina šoka. Žr. 7 skyrių.
5. **Aktyvistai (13D)** – kai fondas įsigyja > 5 % įmonės ir nori pokyčių. Žr. 8 skyrių.
6. **Nauji kriptos listingai** – Binance, Coinbase, Upbit. Žr. 9 skyrių.
7. **🧪 Treniruočių sąskaita** – botas pats „prekiauja“ netikrais pinigais su griežtomis rizikos taisyklėmis. Žr. 10 skyrių. **Pradėk nuo čia: po 1–2 mėn. žinosi, ar botas iš tikrųjų uždirba.**

**Kaip jos sustiprina viena kitą:** jei įmonė neseniai paskelbė gerą naujieną ar jos insideriai pirko, o dabar šokteli apimtis, kainos signalas gauna papildomų taškų. Ir atvirkščiai: kiekviename pranešime matai, ar rinka jau reaguoja (🔥 apimtis ×N).

Botas ieško akcijų ir kriptovaliutų, kuriomis staiga pradedama neįprastai aktyviai prekiauti, ir atsiunčia tau žinutę į Telegram.

**Ką jis tikrina (balas iki 15):**

| Signalas | Taškai |
|---|---|
| Prekybos apimtis ×2.5 nuo 20 d. vidurkio (×5 = 3 tšk.) | 2–3 |
| Kaina +5 % per 3 dienas | 1 |
| Kaina pramušė 20 dienų aukštumą | 1 |
| Kylanti tendencija (virš 50 ir 200 d. vidurkių) | 1 |
| Stipresnė už rinką: +5 % geriau nei SPY / BTC per 20 d. | 1 |
| Kaina prie dienos maksimumo (pirkėjai nepaleidžia) | 1 |
| Reddit paminėjimai išaugo ×3 per parą | 2 |
| 🔔 Gera įmonės naujiena per 3 d. (bloga: −2) | 2 |
| 👤 Insiderių pirkimai per 30 d. (keli insideriai: 3) | 2–3 |
| **Bendra rinka krenta** (SPY / BTC žemiau 50 d. vidurkio) | −2 |

Signalas siunčiamas, kai balas ≥ 5, kaina tą dieną kyla ir yra apimties arba Reddit šuolis.

**Kiekviename signale yra:**
- 🎯 tikslas ir 🛑 stop-loss pagal tos akcijos svyravimą (ATR);
- 💼 kiek vienetų pirkti, kad prarastum ne daugiau nei `RISK_PER_TRADE` (numatyta 50 $);
- 📅 įspėjimas, jei įmonės ataskaita po < 7 d., ir 📰 naujausia naujiena;
- ⚠️ įspėjimai: perkaitusi (RSI > 80), jau +30 %, rinka krenta.

**Botas seka savo rezultatus:** kiekvienas signalas įrašomas į `signals_log.csv`, o `python run.py --report` parodo, kurie pasiekė tikslą 🎯, kurie stop 🛑 ir koks vidutinis rezultatas pagal balą.

Visus nustatymus keisi faile `config.py`.

**Duomenys (nemokami, be raktų):** Yahoo Finance (akcijos), Binance (kripta), ApeWisdom (Reddit paminėjimai).

---

## 1. Paruošimas (≈10 min.)

1. Įsidiek **Python 3.10+** (python.org; Windows'e pažymėk „Add Python to PATH“).
2. Atsidaryk terminalą šiame aplanke ir paleisk:
   ```
   pip install -r requirements.txt
   ```
3. **Susikurk botą:** Telegram'e parašyk **@BotFather** → `/newbot` → sugalvok vardą. Gausi **tokeną** (pvz. `123456:ABC-...`).
4. Parašyk savo naujam botui bet kokią žinutę (pvz. `/start`).
5. Nustatyk tokeną ir sužinok chat ID:
   - Windows (PowerShell): `$env:TELEGRAM_TOKEN="tavo_tokenas"`
   - Mac/Linux: `export TELEGRAM_TOKEN="tavo_tokenas"`
   ```
   python run.py --chat-id
   ```
6. Nustatyk chat ID tuo pačiu būdu (`TELEGRAM_CHAT_ID`) ir patikrink:
   ```
   python run.py --test
   ```
   (Arba abi reikšmes tiesiog įrašyk į `config.py`.)

## 2. Naudojimas

```
python run.py --dry-run     # parodo signalus ekrane, nieko nesiunčia
python run.py               # vienas skenavimas → Telegram
python run.py --loop 60     # skenuoja kas valandą, kol išjungsi
python run.py --only stocks # tik akcijos (arba --only crypto)
python run.py --report      # kaip sekėsi jau išsiųstiems signalams
python run.py --news        # pranešimai, insideriai, aktyvistai, listingai (vieną kartą)
python run.py --paper       # treniruočių sąskaitos būklė
python run.py --daemon      # VISKAS nuolat (rekomenduojama): pranešimai kas 5 min.,
                            # signalai kas 60 min., sekmadienį 19 val. – savaitės ataskaita
```

Tas pats simbolis nekartojamas dažniau nei kartą per 24 h.
JAV rinka dirba **16:30–23:00 Lietuvos laiku**. Sesijos metu šiandienos apimtis perskaičiuojama pagal tai, kiek dienos jau praėjo, todėl pirmą valandą signalai mažiau tikslūs.

## 3. PIRMA patikrink strategiją istoriškai

```
python backtest.py              # su dabartiniais nustatymais
python backtest.py --optimize   # ieško geriausių nustatymų
```

Testas imituoja tikrus sandorius: perka signalo dieną ir parduoda pasiekus tikslą, stop arba po 20 d. Mokesčiai įskaičiuoti. Rezultatai palyginami su **„bet kuria diena“**: jei signalai jos nelenkia, jie nieko neduoda.

- **Vid.** – vidutinis sandoris po mokesčių. **PF** (pelno faktorius) = pelnas / nuostoliai. > 1.3 jau gerai, < 1 reiškia nuostolį.
- **Pagal balą** pamatysi, ar aukštesnis balas iš tikrųjų reiškia geresnius sandorius.
- `--optimize` išbando 64 nustatymų kombinacijas su pirmais 70 % istorijos ir patikrina jas su paskutiniais 30 %, kurių „nematė“. **Rinkis tik tai, kas gerai veikia abiejose dalyse.** Tada įrašyk tas reikšmes į `config.py`.

Ribos: Reddit istorijos nėra; sąraše tik šiandien žinomos įmonės (rezultatai bus kiek per geri); jei tą pačią dieną paliečiamas ir tikslas, ir stop, laikoma, kad pirma stop.

## 4. Kad veiktų 24/7 be tavo kompiuterio

**A variantas: savas serveris (geriausia).** Pigus ES serveris (~4 €/mėn., pvz. Hetzner) arba nuolat įjungtas kompiuteris:
```
python run.py --daemon
```
Naujienos tikrinamos kas 5 min., o greitis čia svarbus.

**B variantas: GitHub Actions (nemokamai).**
1. Susikurk GitHub repozitoriją ir įkelk visus failus (kartu su `.github` aplanku). Rinkis **viešą (public)**: botas veikia kas 15 min. ir privačios repozitorijos nemokamų 2000 min./mėn. neužtektų. Raktai Secrets'uose lieka slapti.
2. Settings → Secrets and variables → Actions → pridėk `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`, `SEC_USER_AGENT` ir (neprivaloma) `ANTHROPIC_API_KEY`, `ALPACA_KEY`, `ALPACA_SECRET`.
3. Viskas. `bot.yml` kas 15 min. paleidžia `python run.py --auto`, kuris pats nusprendžia, ką daryti: pranešimai kiekvieną kartą, signalai kas valandą, sekmadienį – savaitės ataskaita.

⚠️ GitHub serveriai yra JAV, o Binance kartais blokuoja JAV adresus. Botas bando atsarginį adresą; jei kripta vis tiek neveikia, rinkis A variantą. GitHub suplanuoti paleidimai kartais vėluoja 5–15 min.

## 5. Įmonių pranešimai: „įmonė kažką pažadėjo“

Botas stebi **SEC dokumentus** (8-K – JAV įmonės, 6-K – užsienio, pvz. Grab) ir **pranešimus spaudai** (GlobeNewswire, PR Newswire). Iš teksto atpažįsta:

| Svarba 3 (visoms įmonėms) | Svarba 2 (tik tavo sąrašui) |
|---|---|
| 🎯 Įmonė bus įsigyta · ⭐ Įtraukiama į S&P · 📈/📉 Pakėlė / sumažino prognozę · 💰 Akcijų supirkimas · 💊 FDA sprendimas · ⚠️ Naujų akcijų išleidimas · 🚨 Bankrotas | 📝 Kontraktas · 💵 Dividendų didinimas · ✂️ Akcijų skaidymas · 🤝 Partnerystė · 🏗️ Įsigijimas · 👔 Vadovo pasikeitimas |

Žinutėje: kas paskelbta, kaina ir kiek ji jau pajudėjo šiandien, kapitalizacija, nuoroda į originalą. Įmonės mažesnės nei 300 mln. $ praleidžiamos (keičiama `config.py`).

**Paruošimas:**
1. `config.py` faile į `SEC_USER_AGENT` įrašyk savo vardą ir el. paštą (SEC to reikalauja), pvz. `"Jonas Jonaitis jonas@gmail.com"`.
2. Į `MY_PORTFOLIO` įrašyk savo turimas akcijas: apie jas bus pranešama ir apie mažesnės svarbos įvykius.
3. `python run.py --news --dry-run`. Pirmas paleidimas tik įsimena esamus pranešimus; nauji bus rodomi nuo kito karto.

**🤖 AI santraukos (neprivaloma, bet labai rekomenduoju):** užsiregistruok console.anthropic.com, susikurk API raktą ir nustatyk `ANTHROPIC_API_KEY`. Tada Claude perskaitys kiekvieną atrinktą pranešimą, parašys 1–2 sakinių santrauką lietuviškai su skaičiais ir įvertins svarbą 1–5. Neįdomius pranešimus apie nestebimas įmones jis atmes. Naudojamas pigiausias modelis; atrenkama tik keli pranešimai per dieną, tad kaina nedidelė.

**Greitis svarbus:** rinka į tokias naujienas sureaguoja per minutes, todėl geriausia naudoti `--daemon` (žr. 4 skyrių).

## 6. Insiderių pirkimai

Kai vadovai ar direktoriai **už savo pinigus** perka savo įmonės akcijas rinkoje, jie tiki, kad akcija pigi. Tyrimai rodo, kad tokios akcijos vidutiniškai lenkia rinką, ypač kai perka keli insideriai iš karto (klasteris) arba pats CEO/CFO. Pardavimai ignoruojami, nes parduodama dažnai dėl asmeninių priežasčių (mokesčiai, namas).

Botas skaito SEC Form 4 (pateikiami per 2 d. po sandorio) ir praneša apie pirkimus nuo **100 tūkst. $** (`INSIDER_MIN_VALUE`):

> 👤 **XYZ** · Vadovo pirkimas
> Jonas Smith (CEO) nupirko 100,000 akc. po $5.10 = **$510 tūkst.**
> 👥 **Klasteris:** per 30 d. pirko 3 insideriai, iš viso $1.4 mln.

Užsienio įmonės (pvz. Grab) Form 4 neteikia, tad jų insiderių pirkimų nematysi.

## 7. Kilimas po ataskaitos

Kai įmonė **viršija pelno prognozę bent 10 %**, o kaina pašoka **bent +5 %** su **×2 apimtimi**, akcija dažnai kyla dar kelias savaites: didieji fondai perka palaipsniui. Tai vienas geriausiai ištirtų rinkos efektų (post-earnings drift).

- Tikrinamos visos stebimos, tavo ir Reddit populiarios akcijos (duomenys iš Yahoo, kartą per dieną).
- **Bet kuriai** JAV įmonei, kuri paskelbia rezultatus (8-K 2.02) ir kurios kaina tą dieną juda ±5 %, ateina pranešimas „📊 Ataskaita, kaina +X %“.
- **Stop** = kaina prieš ataskaitą: jei akcija ten grįžta, idėja nebegalioja. **Tikslas** = 2× rizika.
- Ataskaitoje (`--report`) šie sandoriai skaičiuojami atskirai, kad matytum, kuri strategija tau veikia geriau.

## 8. Aktyvistai investuotojai (SEC 13D)

Kai fondas įsigyja **daugiau nei 5 %** įmonės ir nori daryti įtaką (pakeisti vadovybę, priversti parduoti įmonę ar supirkti akcijas), jis per kelias dienas privalo pateikti 13D. Žinomi aktyvistai (Elliott, Starboard, Icahn, Trian…) dažnai pasiekia, kad akcija pakiltų. Botas parodo, kas pirko ir **ko nori** (13D 4 punktas; su AI raktu – santrauka lietuviškai).

Pasyvūs fondai (13G) ignoruojami. Pakeitimai (13D/A) siunčiami tik apie tavo stebimas akcijas. Aktyvisto atėjimas įrašomas į bendrą atmintį, tad kainos signalas tai akcijai gauna +2.

## 9. Nauji kriptovaliutų listingai

Botas kas 5 min. lygina **Binance, Coinbase ir Upbit** (didžiausia Korėjos birža) prekybos porų sąrašus ir skaito Binance skelbimus apie naujus listingus. Žinutėje matai, kur moneta jau prekiaujama, tad žinai, kur ją galima nupirkti dabar.

Kai Coinbase pora pasirodo „tik pavedimų“ režimu, prekyba dažnai prasideda netrukus: botas praneša ir tada, kai ji tikrai prasideda.

⚠️ Tai **pati rizikingiausia** strategija: šuoliai būna dideli, bet trumpi, o profesionalai su greitesniais įrankiais būna pirmesni. Naudok mažas sumas.

## 10. 🧪 Treniruočių sąskaita ir rizikos kontrolė

Botas su **10 000 virtualių $** pats perka pagal savo signalus (nuo balo 7, o po ataskaitų signalus perka visada) ir parduoda pasiekus tikslą, stop arba po ~20 prekybos dienų. Kiekviena žinutė parodo, ką jis padarė: „🧪 nupirkta 142 vnt. už $1,420“ arba „🧪 praleista – jau 6 pozicijos“.

**Rizikos taisyklės** (`config.py`, galioja ir tau tikroje sąskaitoje):
| Taisyklė | Numatyta |
|---|---|
| Rizika vienam sandoriui (iki stop-loss) | 1 % sąskaitos |
| Viena pozicija ne daugiau kaip | 20 % sąskaitos |
| Atvirų pozicijų daugiausia | 6 |
| Viename sektoriuje daugiausia | 2 (kriptos – 3) |
| Dienos nuostolio riba | −3 % → iki rytojaus naujų sandorių nebėra |

`python run.py --paper` arba sekmadienio ataskaita parodo: sąskaitos vertę, laimėtų sandorių dalį, PF ir svarbiausia – **ar botas lenkia S&P 500**. Jei po 1–2 mėn. nelenkia, tikrų pinigų jam neduok: keisk nustatymus arba tiesiog pirk ETF.

**Alpaca (neprivaloma):** užsiregistruok alpaca.markets (nemokama, galima iš ES), susikurk *Paper Trading* API raktus ir nustatyk `ALPACA_KEY` / `ALPACA_SECRET`. Tada akcijų sandoriai su stop ir tikslu bus siunčiami ir į Alpaca: matysi juos tikros platformos aplinkoje su tikrais vykdymais. Kriptos sandoriai lieka tik virtualioje sąskaitoje.

---

**Svarbu:** tai neįprasto aktyvumo signalai, ne prognozės ir ne patarimas pirkti. Kai „visi perka“, didelė dalis kilimo dažnai jau būna įvykusi. Pigios akcijos ir monetos su Reddit triukšmu dažnai būna „pump & dump“ schemos. Rizikuok tik tiek, kiek gali prarasti. Jei signalus kada nors skelbsi kitiems, pasitikrink investicinių rekomendacijų taisykles (Lietuvos bankas, MAR).
