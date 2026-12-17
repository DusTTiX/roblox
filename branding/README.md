# IceBreak – branding

- `logo/final/`: **finální verze** jako SVG a PNG, tyhle soubory se už needitují:
  - `icebreak-logo-final.*`: základní logo (v7),
  - `icebreak-logo-deco-final.*`: varianta s ledovými krystaly a kaktusem.
- `logo/icebreak-logo-deco.svg`: varianta s dekoracemi: ledové krystaly, upravený vršek ledové kostky a kaktus s kytkou (`build_logo_deco.py`).
- `logo/icebreak-logo.svg`: hlavní logo na jednom řádku. Je to vektor bez překryvů, takže se dá přetáhnout do Figmy jako čisté vrstvy.
- `logo/export/`: PNG s průhledným pozadím (`icebreak-logo.png` ve 2×, `icebreak-logo-1x.png`).
- Vrstvy v SVG: `outline`, `word-ice`, `word-break`, `ice-cube`, `cube-letter`, `crack-1` … `crack-3`. Praskliny jdou na loading screenu odkrývat postupně.

Přegenerování:

```
pip install fonttools brotli skia-pathops
cd branding/logo && python3 build_logo.py && python3 build_logo_deco.py && python3 make_exports.py
```

Font: Luckiest Guy (Astigmatic), licence Apache 2.0.
