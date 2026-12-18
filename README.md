# date-firme: date firme după CUI din ANAF (Python)

Client Python fără dependențe pentru **datele unei firme după CUI/CIF**: denumire, Reg. Com., sediu social, cod CAEN, formă juridică, plătitor de TVA, TVA la încasare, split TVA, înregistrare în e-Factura, firmă inactivă sau radiată. Datele vin din serviciul public ANAF, prin [API-ul Date firme MentorSync](https://mentorsync.ro/date-firme) (cache de o zi, ultima copie păstrată când ANAF nu răspunde).

Include și **validarea cifrei de control a CUI-ului**, care merge fără cheie și fără internet.

## Instalare

```bash
pip install date-firme
```

Python 3.9 sau mai nou.

## Folosire

```python
from date_firme import DateFirme, DateFirmeError, is_valid_cui, normalize_cui

is_valid_cui("RO14399840")      # True, fără cheie și fără rețea
normalize_cui("RO 14.399.840")  # "14399840"

firme = DateFirme("ms_...")  # cheia ta MentorSync

try:
    firma = firme.lookup("RO14399840")
    print(firma["name"])            # DANTE INTERNATIONAL SA
    print(firma["trade_register"])
    print(firma["vat_code"])        # cu RO doar pentru plătitorii de TVA
    print(firma["address"]["city"])
    if firma["deleted"] or firma["inactive"]:
        ...  # refuză factura
    print(firme.remaining)          # căutări rămase luna aceasta
except DateFirmeError as e:
    # e.error: invalid_cui, not_found, invalid_key, quota_exceeded,
    #          anaf_unavailable, too_many_requests, network_error
    print(e.error, e)
```

Un CUI cu cifra de control greșită este refuzat local, fără să consume o căutare. `stale: True` înseamnă că ANAF nu a răspuns și ai primit ultima copie păstrată.

## Cheie API

Cheia este gratuită: o ceri pe e-mail de pe https://mentorsync.ro/date-firme#cheie. O cheie are 100 de căutări pe lună.

## Alte variante

- Node.js: [`@fast-it/date-firme`](https://www.npmjs.com/package/@fast-it/date-firme)
- PHP: [`fast-it/date-firme`](https://packagist.org/packages/fast-it/date-firme)
- n8n: [`n8n-nodes-date-firme`](https://www.npmjs.com/package/n8n-nodes-date-firme)
- Apify: [Romania Company Data by CUI (ANAF)](https://apify.com/fast-it/romania-company-data-anaf)
- Server MCP pentru asistenți AI: `https://api.mentorsync.ro/mcp` (`ro.fast-it/date-firme` în registrul MCP)

---

## English

A dependency-free Python client for **Romanian company data by CUI/CIF** (fiscal code): name, trade register number, registered address, CAEN code, legal form, VAT payer status, VAT on collection, split VAT, e-Factura registration, inactive or deregistered status. Data comes from ANAF's public service through the [MentorSync Date firme API](https://mentorsync.ro/date-firme). It also checks the CUI control digit offline.

```python
from date_firme import DateFirme
firma = DateFirme("ms_...").lookup("RO14399840")
```

Get a free API key (100 lookups a month) at https://mentorsync.ro/date-firme. Errors raise `DateFirmeError` with an `error` code and the HTTP `status`.

## Teste / Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

Licență MIT / MIT License.
