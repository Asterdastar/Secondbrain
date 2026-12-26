# Mapa na internetu (jednou, asi 15 minut)

Web běží na tvém notebooku a Cloudflare k němu dá jen adresu. Nic se nikam nenahrává, takže není žádný limit na místo. Mapu otevře jen ten, kdo má heslo.

**Funguje, jen když je notebook zapnutý, připojený a ty jsi přihlášený ve Windows.** Zamčená obrazovka nevadí, spánek, vypnutí a odhlášení ano. Pak web ukáže chybu Cloudflare. Nic se tím neztratí, po zapnutí zase naběhne sám.

**Potřebuješ vlastní doménu** (platí se ročně). Účet na Cloudflare i tunel jsou zdarma.

1. **Doména:** založ si účet na <https://dash.cloudflare.com/sign-up> a přidej do něj svou doménu s plánem Free. Když je koupená jinde, Cloudflare ti ukáže, jaké nameservery u prodejce nastavit. Počkej, až u ní bude **Active**, může to trvat i den.
2. **Web na notebooku:** v PowerShellu v rozbalené složce spusť (cestu a doménu napiš svoje):
   ```powershell
   python obsidian/setup.py "C:/cesta/k/vaultu" --web https://mapa.tvojedomena.cz
   ```
   Web se hned spustí a pak naběhne po každém přihlášení, bez okna. Na <http://127.0.0.1:8765> uvidíš políčko na heslo. Pak notebook restartuj, přihlas se a otevři tu adresu znovu. Když tam políčko není, pošli screenshot.
3. **Heslo:** nastav si vlastní podle části [Heslo](#heslo). Když to přeskočíš, platí dlouhé heslo, které se vymyslelo samo.
4. **Tunel:** spusť `winget install Cloudflare.cloudflared -e`. V Cloudflare pak otevři **Networking**, **Tunnels**, **Create a tunnel**, pojmenuj ho `notebook` a vyber **Windows**. Příkaz, který končí dlouhým kódem (`cloudflared.exe service install …`), zkopíruj do **nového** PowerShellu spuštěného **jako správce**. Počkej, až se tunel připojí.
5. **Adresa:** u tunelu **Routes**, **Add route**, **Published application**. Subdomain `mapa`, Domain tvoje doména, Service URL přesně `http://127.0.0.1:8765`. Dej **Add route**.
6. **Jen šifrovaně:** u domény **SSL/TLS**, **Edge Certificates**, zapni **Always Use HTTPS**.
7. Otevři adresu webu a napiš heslo, klidně i v mobilu. Nebo otevři odkaz ze souboru `secondbrain-odkaz.txt` ve své uživatelské složce, ten přihlásí sám. V každém prohlížeči stačí jednou, pak už jen adresa webu. Dokud nemáš žádné pojmy, napíše „Mapa tu ještě není“. To je správně, mapu udělá první `/ingest`.

**Aby notebook neusnul:** v nastavení Windows, **Systém**, **Napájení a baterie**, dej u zapojeného do zásuvky uspání na **Nikdy**. Když ho zavíráš, nastav i zavření víka na **Nedělat nic**.

## Heslo

Otevři PowerShell **ve složce vaultu** a spusť (sám, ne přes agy):
```powershell
python secondbrain/scripts/server.py --heslo
```
Dvakrát napiš nové heslo, aspoň 12 znaků, třeba čtyři slova, která k sobě nepatří. Nepoužívej heslo, které máš i jinde. Při psaní se nic neukazuje, to je v pořádku. Příkaz napíše, jestli už platí. Všechny prohlížeče se tím odhlásí. Stejně heslo změníš, i když ho zapomeneš.

**Dokud si žádné nenastavíš,** platí heslo, které vymyslel `setup.py`. Najdeš ho v souboru `secondbrain-odkaz.txt` ve své uživatelské složce (do Průzkumníka napiš `%USERPROFILE%`): je to všechno za `#`.

Když jsi právě nainstaloval novou verzi, nejdřív restartuj notebook. Do té doby platí jen staré heslo.

## Co je dobré vědět

- **Co se z notebooku dá otevřít:** jen mapa a kresby, které v ní jsou. Zápisky, deník ani materiály ne. Cloudflare nic z toho neukládá, ale data přes něj cestou projdou.
- **Cizí nebo školní počítač:** odkaz otevírej jen v anonymním okně. Jinak tam mapa zůstane otevřená rok.
- **Klíč, odkaz s heslem ani kód tunelu nikam neposílej, ani AI.** Když ti heslo uteče, nastav si [nové](#heslo), staré přestane platit hned. Když uteče kód tunelu, smaž tunel a udělej kroky 4 a 5 znovu.
- **Web nejde:** otevři na notebooku <http://127.0.0.1:8765>. Když tam políčko na heslo není (třeba po nové verzi Pythonu), spusť znovu krok 2. Když tam je, podívej se v Cloudflare, jestli je tunel **Healthy**.
- **Vypnout web:** v Cloudflare smaž tunel. Ve Správci úloh, **Aplikace po spuštění**, vypni `Second brain` (může tam být jako Python) a restartuj.

Názvy tlačítek jsou podle dokumentace Cloudflare z 25. 12. 2026. Web je vyzkoušený na počítači, s Cloudflare a opravdovou doménou ještě ne. Kdyby něco nesedělo, pošli screenshot, ale bez kódu tunelu.
