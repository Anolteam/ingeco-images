#!/usr/bin/env python3
"""Idempotent 100% fictive dataset generator and MySQL/MariaDB loader."""

from __future__ import annotations

import hashlib
import json
import os
import random
import secrets
import sys
import time

import pymysql

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "ingeco_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ingeco_fictif_93")
DB_NAME = os.getenv("DB_NAME", "ingeco_connect")
DEMO_USER_PASSWORD = os.getenv("DEMO_USER_PASSWORD", "IngecoDemo2026!")
FORCE_RESEED = os.getenv("FORCE_RESEED", "false").strip().lower() == "true"

PBKDF2_ITERATIONS = 600_000
INSERTION_ORDER = [
    "UTILISATEUR",
    "STRUCTURE_PARTENAIRE",
    "VEHICULE",
    "MODULE_FORMATION",
    "OFFRE_EMPLOI",
    "FORMATION",
    "DISPOSITIF_JEUNESSE",
    "RESSOURCE_NUMERIQUE",
    "SERVICE_PROXIMITE",
    "EVENEMENT_AGENDA",
    "ACTUALITE",
    "USAGER",
    "CHAUFFEUR",
    "FAVORI",
    "HISTORIQUE_DEMARCHE",
    "CANDIDATURE_EMPLOI",
    "PREINSCRIPTION_FORMATION",
    "PROFIL_JEUNE_CV",
    "RESERVATION_ESPACE",
    "DEMANDE_INTERVENTION",
    "PROJET_ENTREPRENEUR",
    "ACCOMPAGNEMENT_PROJET",
    "INSCRIPTION_EVENEMENT",
    "CONDUIRE",
    "SUIVRE",
    "BON_TRANSPORT",
    "TRAJET_RESERVATION",
]

DEMO_ACCOUNTS = {
    1: {
        "email": "usager@ingeco-test.fr",
        "prenom": "Camille",
        "nom": "Durand",
        "type_profil": "usager",
        "statut": "habitant",
    },
    2: {
        "email": "admin@ingeco-test.fr",
        "prenom": "Nadia",
        "nom": "Benali",
        "type_profil": "admin",
        "statut": "habitant",
    },
    18501: {
        "email": "chauffeur@ingeco-test.fr",
        "prenom": "Karim",
        "nom": "Mansouri",
        "type_profil": "chauffeur",
        "statut": "adulte_reconversion",
    },
}


def hash_password_pbkdf2(password: str) -> str:
    """Hash a password using the exact pbkdf2_sha256 format expected by ingeco-back."""
    salt_hex = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${digest.hex()}"


def wait_for_db(max_retries: int = 30, delay: float = 2.0) -> pymysql.Connection:
    """Wait until MariaDB/MySQL accepts connections and return an open connection."""
    print(f"[DB-SEED] Waiting for MariaDB at {DB_HOST}:{DB_PORT}/{DB_NAME}...")
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            conn = pymysql.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
                connect_timeout=5,
            )
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
            print(f"[DB-SEED] Connected to {DB_HOST}:{DB_PORT}/{DB_NAME}.")
            return conn
        except Exception as exc:  # pragma: no cover - runtime retry loop
            last_err = exc
            print(f"[DB-SEED] Attempt {attempt}/{max_retries} failed ({exc}); retrying in {delay}s...")
            time.sleep(delay)
    raise RuntimeError(f"Could not connect to database: {last_err}")


def normalize_fictive_dataset(data: dict[str, list[dict]]) -> None:
    """Fix uniqueness collisions and compatibility issues in the generated fictive dataset."""
    demo_hash = hash_password_pbkdf2(DEMO_USER_PASSWORD)

    used_immats: set[str] = set()
    letters = "ABCDEFGHJKLMNPQRSTVWXYZ"
    for row in data.get("VEHICULE", []):
        immat = row.get("immatriculation", "")
        while not immat or immat in used_immats:
            immat = (
                f"{random.choice(letters)}{random.choice(letters)}-"
                f"{random.randint(100, 999)}-"
                f"{random.choice(letters)}{random.choice(letters)}"
            )
        used_immats.add(immat)
        row["immatriculation"] = immat

    used_codes: set[str] = set()
    for row in data.get("BON_TRANSPORT", []):
        code = row.get("code_bon", "")
        while not code or code in used_codes:
            code = f"BON-93-{random.randint(100000, 999999)}"
        used_codes.add(code)
        row["code_bon"] = code

    for row in data.get("UTILISATEUR", []):
        uid = int(row["id_utilisateur"])
        row["mot_de_passe_hash"] = demo_hash
        row["statut"] = row.get("statut") or "habitant"
        row["type_profil"] = row.get("type_profil") or ("chauffeur" if uid > 18500 else "usager")
        if uid in DEMO_ACCOUNTS:
            row.update(DEMO_ACCOUNTS[uid])


def bulk_insert(cursor: pymysql.cursors.Cursor, table: str, rows: list[dict], batch_size: int = 1000) -> int:
    """Insert rows in batches using parameterized statements."""
    if not rows:
        return 0
    columns = list(rows[0].keys())
    col_sql = ", ".join(f"`{col}`" for col in columns)
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO `{table}` ({col_sql}) VALUES ({placeholders})"

    inserted = 0
    for idx in range(0, len(rows), batch_size):
        batch = rows[idx : idx + batch_size]
        values = [tuple(item.get(col) for col in columns) for item in batch]
        cursor.executemany(sql, values)
        inserted += len(values)
    return inserted


def main() -> int:
    start_time = time.time()
    conn = wait_for_db()
    json_path = "/tmp/donnees_ingeco_100k.json"

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS cnt FROM `UTILISATEUR`")
            existing_count = int(cursor.fetchone()["cnt"])

        if existing_count > 0 and not FORCE_RESEED:
            print(f"[DB-SEED] Database already seeded ({existing_count:,} users present); skipping.")
            return 0

        if existing_count > 0 and FORCE_RESEED:
            print("[DB-SEED] FORCE_RESEED=true -> truncating all fictive tables...")
            with conn.cursor() as cursor:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
                for table in reversed(INSERTION_ORDER):
                    cursor.execute(f"TRUNCATE TABLE `{table}`;")
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
            conn.commit()

        print("[DB-SEED] Generating 100,000 fictive records in /tmp...")
        os.chdir("/tmp")
        sys.path.insert(0, "/app")
        import generate_dataset

        generate_dataset.generate_all_data()

        with open(json_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)

        normalize_fictive_dataset(data)

        print("[DB-SEED] Loading fictive records into MariaDB...")
        total_rows = 0
        with conn.cursor() as cursor:
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cursor.execute("SET UNIQUE_CHECKS = 0;")
            for table in INSERTION_ORDER:
                rows = data.get(table, [])
                count = bulk_insert(cursor, table, rows)
                total_rows += count
                print(f"[DB-SEED]   {table:<26} : {count:,} rows")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
            cursor.execute("SET UNIQUE_CHECKS = 1;")
        conn.commit()

        elapsed = time.time() - start_time
        print(f"[DB-SEED] Seed completed: {total_rows:,} fictive rows inserted in {elapsed:.2f}s.")
        return 0
    except Exception as exc:
        conn.rollback()
        print(f"[DB-SEED] ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if os.path.exists(json_path):
            os.remove(json_path)
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
