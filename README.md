# Authentik License Key Generator

**⚠️ FOR EDUCATIONAL USE ONLY ⚠️**

This tool demonstrates the generation of Authentik-compatible license keys using elliptic curve cryptography and JWT signing. It is intended solely for educational purposes to illustrate cryptographic workflows and should not be used to circumvent licensing mechanisms or generate unauthorized licenses.

---

## Overview

This project showcases how to:

- Generate a root CA, intermediate CA, and leaf certificates using elliptic curve cryptography.
- Create a certificate chain and export it in PEM format.
- Sign a JWT license key using the leaf certificate's private key.
- Embed the certificate chain in the JWT header for Authentik compatibility.

## Requirements

- Python 3.10+
- Required libraries: `cryptography`, `pyjwt`, `argparse`

---

## Usage

### 1. Generate Keys and Certificates:

```
python keygen.py init-keys --outdir ./certs
```

This command generates the following files:

- `root_key.pem` / `root_cert.pem`
- `int_key.pem` / `int_cert.pem`
- `leaf_key.pem` / `leaf_cert.pem`
- `cert_chain.pem`

You must replace the `public.pem` file inside `authentik/enterprise` folder with the generated `root_cert.pem`.

### 2. Create a JWT Licensed Key:

```
python keygen.py create-jwt --keysdir ./certs --install-id <INSTALL_ID> --name "Demo License" --internal 10 --external 5 --flags demo --valid-days 30
```

This command generates a `license.jwt` file containing the signed JWT license key. You can use the contents of this file as a valid license key.

## Resources

- [Authentik GitHub Repository](https://github.com/goauthentik/authentik)
- [Authentik Pricing Information](https://goauthentik.io/pricing/)

---

## Educational Intent

This project is designed for learning purposes only. It is not intended to be used for unauthorized licensing or to bypass commercial licensing mechanisms.

---

## Support Authentik

If you are an enterprise or commercial user, consider supporting the Authentik project by purchasing a license. Authentik offers an open-source version as well as enterprise solutions with additional features and support.

- [Authentik Enterprise Information](https://docs.goauthentik.io/enterprise/)
- [Authentik Pricing Details](https://goauthentik.io/pricing/)

By supporting Authentik, you contribute to the sustainability and growth of open-source identity management solutions.
