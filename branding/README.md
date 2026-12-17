# IceBreak – branding

- `logo/final/`: **finální verze** jako SVG a PNG, tyhle soubory se už needitují:
  - `icebreak-logo-final.*`: základní logo (v7),
  - `icebreak-logo-deco-final.*`: varianta s ledovými krystaly a kaktusem.
- `logo/icebreak-logo-deco.svg`: varianta s dekoracemi: ledové krystaly, upravený vršek ledové kostky a kaktus s kytkou (`build_logo_deco.py`).
- `logo/icebreak-logo.svg`: hlavní logo na jednom řádku. Je to vektor bez překryvů, takže se dá přetáhnout do Figmy jako čisté vrstvy.
- `logo/export/`: PNG s průhledným pozadím (`icebreak-logo.png` ve 2×, `icebreak-logo-1x.png`).
- Vrstvy v SVG: `outline`, `word-ice`, `word-break`, `ice-cube`, `cube-letter`, `crack-1` … `crack-3`. Praskliny jdou na loading screenu odkrývat postupně.

## Loading screen

**Finální verze** je v `loading/final/`: obrázky pro Roblox (`final/roblox/`), SVG zdroje, `layout.json`, náhled `preview.html` a kopie skriptu `LoadingScreen.client.luau`. Patří k ní i pozadí (přechod z ledově modré přes tmavě fialovou do pouštně hnědé) a ukazatel průběhu (kulatý, tlustý tmavý obrys, lesk, barevný přechod z ledu do pouště). Obojí je ve skriptu a má zůstat tak, jak je. Tyhle soubory se už needitují.

- `loading/roblox/`: obrázky k nahrání do Robloxu: `icebreak-loading-0..3.png` (stavy loga při 0 %, 30 %, 60 % a 90 %) a `icebreak-shard-1..6.png` (střepy).
- `loading/stage-*.svg`, `loading/shard-*.svg`: vektorové zdroje, `loading/layout.json`: kde v obrázku leží kostka.
- `loading/preview.html`: náhled animace v prohlížeči.
- Skript: `src/ReplicatedFirst/LoadingScreen.client.luau` (LocalScript do ReplicatedFirst, do `CONFIG` doplň ID nahraných obrázků).
- Přegenerování: `cd branding/loading && python3 build_loading.py`.

Přegenerování loga:

```
pip install fonttools brotli skia-pathops
cd branding/logo && python3 build_logo.py && python3 build_logo_deco.py && python3 make_exports.py
```

Font: Luckiest Guy (Astigmatic), licence Apache 2.0.
