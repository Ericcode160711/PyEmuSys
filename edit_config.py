import base64
import json
import os
from pathlib import Path

# 优先使用 AES-GCM，其次 RSA，最后回退到旧的 Base64/Base85 编码
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except Exception:
    AESGCM = None

# 尝试导入 RSA 所需的模块（可能与 cryptography 同包）
try:
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import serialization, hashes
    RSA_AVAILABLE = True
except Exception:
    RSA_AVAILABLE = False

script_path = Path(__file__).resolve()
config_dir = script_path.parent / ".sys_boot_file" / "config"
config_file = config_dir / "config.json"
# AES 密钥文件
key_file = config_dir / "key.bin"
# RSA 密钥对文件
rsa_priv_file = config_dir / "key_rsa_priv.pem"
rsa_pub_file = config_dir / "key_rsa_pub.pem"

is_strip = False
AES_VERSION = "AES-1"
RSA_VERSION = "RSA-1"
LEGACY_VERSION = "LEGACY-1"


def ensure_config_dir():
    # 确保配置目录存在，用于保存 config.json、key.bin、RSA 密钥
    config_dir.mkdir(parents=True, exist_ok=True)


def open_config_file():
    # 打开配置文件，并判断是否为空文件
    global is_strip
    ensure_config_dir()
    if not config_file.exists():
        config_file.touch()
        is_strip = True
        return

    with open(config_file, 'r', encoding='utf-8') as file:
        content_text = file.read()
    is_strip = not content_text.strip()


# ---------------- AES 相关 ----------------
def load_key():
    # 读取已有 AES 密钥文件，用于解密存储的密码
    if not AESGCM:
        raise RuntimeError("cryptography package is required for AES encryption")
    if not key_file.exists() or key_file.stat().st_size != 32:
        raise FileNotFoundError("AES key file is missing or invalid")
    return key_file.read_bytes()


def load_or_create_key():
    # 读取现有密钥，若不存在则生成一个新的 256 位 AES 密钥并写入文件
    if not AESGCM:
        raise RuntimeError("cryptography package is required for AES encryption")
    ensure_config_dir()
    if key_file.exists() and key_file.stat().st_size == 32:
        return key_file.read_bytes()
    key = AESGCM.generate_key(bit_length=256)
    key_file.write_bytes(key)
    try:
        os.chmod(key_file, 0o600)
    except OSError:
        pass
    return key


# ---------------- RSA 相关 ----------------
def load_or_create_rsa_keys():
    # 生成或读取 RSA 密钥对（2048 位），私钥保存在 rsa_priv_file，公钥保存在 rsa_pub_file
    if not RSA_AVAILABLE:
        raise RuntimeError("RSA support not available")
    ensure_config_dir()
    if rsa_priv_file.exists() and rsa_pub_file.exists():
        return
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    rsa_priv_file.write_bytes(priv_pem)
    try:
        os.chmod(rsa_priv_file, 0o600)
    except OSError:
        pass
    public_key = private_key.public_key()
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    rsa_pub_file.write_bytes(pub_pem)


def load_rsa_public():
    if not RSA_AVAILABLE:
        raise RuntimeError("RSA support not available")
    if not rsa_pub_file.exists():
        raise FileNotFoundError("RSA public key missing")
    pub_pem = rsa_pub_file.read_bytes()
    public_key = serialization.load_pem_public_key(pub_pem)
    return public_key


def load_rsa_private():
    if not RSA_AVAILABLE:
        raise RuntimeError("RSA support not available")
    if not rsa_priv_file.exists():
        raise FileNotFoundError("RSA private key missing")
    priv_pem = rsa_priv_file.read_bytes()
    private_key = serialization.load_pem_private_key(priv_pem, password=None)
    return private_key


# ---------------- Legacy 编码（可回退） ----------------
def _legacy_encode_password(passwd: str) -> str:
    # 旧的密码编码方式：Base64 -> 5 次 Base85 -> Base64
    data = passwd.encode("utf-8")
    data = base64.b64encode(data)
    for _ in range(5):
        data = base64.b85encode(data)
    return base64.b64encode(data).decode("ascii")


def _legacy_decode_password(encoded_passwd: str) -> str:
    # 解码旧的密码编码方式
    decoded = base64.b64decode(encoded_passwd.encode("ascii"))
    for _ in range(5):
        decoded = base64.b85decode(decoded)
    return base64.b64decode(decoded).decode("utf-8")


# ---------------- 加解密统一接口 ----------------
def encrypt_password(passwd: str):
    """
    优先尝试 AES-GCM 加密；若不可用则尝试 RSA 公钥加密；若也不可用则使用旧的编码方式。
    返回 (encoded_string, version)
    """
    if AESGCM:
        key = load_or_create_key()
        aesgcm = AESGCM(key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, passwd.encode("utf-8"), None)
        payload = nonce + ciphertext
        return base64.b64encode(payload).decode("ascii"), AES_VERSION

    if RSA_AVAILABLE:
        load_or_create_rsa_keys()
        public_key = load_rsa_public()
        ciphertext = public_key.encrypt(
            passwd.encode("utf-8"),
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
        )
        return base64.b64encode(ciphertext).decode("ascii"), RSA_VERSION

    return _legacy_encode_password(passwd), LEGACY_VERSION


def decrypt_password(encoded_passwd: str, version=None) -> str:
    """
    根据 version 选择解密方式：AES/GCM、RSA 或 Legacy。
    """
    if version == AES_VERSION:
        if not AESGCM:
            raise RuntimeError("AES decryption requested but AES support missing")
        key = load_key()
        payload = base64.b64decode(encoded_passwd.encode("ascii"))
        nonce = payload[:12]
        ciphertext = payload[12:]
        return AESGCM(key).decrypt(nonce, ciphertext, None).decode("utf-8")

    if version == RSA_VERSION:
        if not RSA_AVAILABLE:
            raise RuntimeError("RSA decryption requested but RSA support missing")
        private_key = load_rsa_private()
        ciphertext = base64.b64decode(encoded_passwd.encode("ascii"))
        plain = private_key.decrypt(
            ciphertext,
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
        )
        return plain.decode("utf-8")

    return _legacy_decode_password(encoded_passwd)


# ---------------- 配置读写 ----------------
def read_config():
    # 读取配置文件中的用户信息和密码，如果已加密则解密密码
    global user, passwd, machine
    ensure_config_dir()
    if not config_file.exists() or config_file.stat().st_size == 0:
        user = ""
        passwd = ""
        machine = ""
        return

    with open(config_file, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            user = ""
            passwd = ""
            machine = ""
            return

    user = data.get('user', "")
    machine = data.get('machine', "")
    encoded_passwd = data.get('passwd', "")
    version = data.get('version')
    if encoded_passwd:
        passwd = decrypt_password(encoded_passwd, version)
    else:
        passwd = ""


def write_config(user, passwd, machine):
    # 将密码加密后写入配置文件，保存加密版本号以兼容不同解密逻辑
    final, version = encrypt_password(passwd)
    config_data = {
        "version": version,
        "user": user,
        "passwd": final,
        "machine": machine
    }
    ensure_config_dir()
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config_data, f, indent=4, ensure_ascii=False)
