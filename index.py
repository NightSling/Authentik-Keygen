import os
import argparse
import datetime
import base64
import jwt

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID


def write_pem(path, obj):
    with open(path, "wb") as f:
        if isinstance(obj, ec.EllipticCurvePrivateKey):
            f.write(
                obj.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.TraditionalOpenSSL,
                    encryption_algorithm=serialization.NoEncryption(),
                )
            )
        elif isinstance(obj, x509.Certificate):
            f.write(obj.public_bytes(serialization.Encoding.PEM))
        else:
            f.write(obj)


def generate_root_ca():
    key = ec.generate_private_key(ec.SECP521R1())
    subject = issuer = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "Demo Root CA")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.utcnow())
        .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=1), critical=True)
        .sign(key, hashes.SHA512())
    )
    return key, cert


def generate_intermediate_ca(root_key, root_cert):
    key = ec.generate_private_key(ec.SECP521R1())
    subject = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "Demo Intermediate CA")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(root_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.utcnow())
        .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(root_key, hashes.SHA512())
    )
    return key, cert


def generate_leaf_cert(int_key, int_cert):
    key = ec.generate_private_key(ec.SECP521R1())
    subject = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "Demo License Signer")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(int_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.utcnow())
        .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(int_key, hashes.SHA512())
    )
    return key, cert


def cmd_init_keys(args):
    os.makedirs(args.outdir, exist_ok=True)

    root_key, root_cert = generate_root_ca()
    int_key, int_cert = generate_intermediate_ca(root_key, root_cert)
    leaf_key, leaf_cert = generate_leaf_cert(int_key, int_cert)

    write_pem(os.path.join(args.outdir, "root_key.pem"), root_key)
    write_pem(os.path.join(args.outdir, "root_cert.pem"), root_cert)
    write_pem(os.path.join(args.outdir, "int_key.pem"), int_key)
    write_pem(os.path.join(args.outdir, "int_cert.pem"), int_cert)
    write_pem(os.path.join(args.outdir, "leaf_key.pem"), leaf_key)
    write_pem(os.path.join(args.outdir, "leaf_cert.pem"), leaf_cert)

    with open(os.path.join(args.outdir, "cert_chain.pem"), "wb") as f:
        f.write(leaf_cert.public_bytes(serialization.Encoding.PEM))
        f.write(int_cert.public_bytes(serialization.Encoding.PEM))
        f.write(root_cert.public_bytes(serialization.Encoding.PEM))

    print(f"Keys and certificates written to {args.outdir}")


def cmd_create_jwt(args):
    with open(os.path.join(args.keysdir, "leaf_key.pem"), "rb") as f:
        leaf_key = serialization.load_pem_private_key(f.read(), password=None)

    with open(os.path.join(args.keysdir, "leaf_cert.pem"), "rb") as f:
        leaf_cert = x509.load_pem_x509_certificate(f.read())
    with open(os.path.join(args.keysdir, "int_cert.pem"), "rb") as f:
        int_cert = x509.load_pem_x509_certificate(f.read())

    payload = {
        "aud": f"enterprise.goauthentik.io/license/{args.install_id}",
        "exp": int((datetime.datetime.utcnow() + datetime.timedelta(days=args.valid_days)).timestamp()),
        "name": args.name,
        "internal_users": args.internal,
        "external_users": args.external,
        "license_flags": args.flags,
    }

    x5c = [
        base64.b64encode(leaf_cert.public_bytes(
            serialization.Encoding.DER)).decode("ascii"),
        base64.b64encode(int_cert.public_bytes(
            serialization.Encoding.DER)).decode("ascii"),
    ]
    headers = {"alg": "ES512", "typ": "JWT", "x5c": x5c}

    print(jwt.encode)
    token = jwt.encode(payload, leaf_key, algorithm="ES512", headers=headers)

    with open(os.path.join(args.keysdir, "license.jwt"), "w") as f:
        f.write(token)

    print("JWT generated and saved to license.jwt")
    print("JWT:", token)


def main():
    parser = argparse.ArgumentParser(description="License key generator CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init-keys
    p_init = subparsers.add_parser(
        "init-keys", help="Generate root, intermediate, and leaf keys/certs")
    p_init.add_argument("--outdir", default="license_demo",
                        help="Output directory")
    p_init.set_defaults(func=cmd_init_keys)

    # create-jwt
    p_jwt = subparsers.add_parser(
        "create-jwt", help="Create a JWT using existing keys/certs")
    p_jwt.add_argument("--keysdir", default="license_demo",
                       help="Directory containing generated keys")
    p_jwt.add_argument("--install-id", required=True, help="Install ID")
    p_jwt.add_argument("--name", default="Demo License", help="License name")
    p_jwt.add_argument("--internal", type=int, default=10,
                       help="Internal user count")
    p_jwt.add_argument("--external", type=int, default=5,
                       help="External user count")
    p_jwt.add_argument("--flags", nargs="*",
                       default=[], help="License flags")
    p_jwt.add_argument("--valid-days", type=int, default=30,
                       help="Validity period in days")
    p_jwt.set_defaults(func=cmd_create_jwt)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
