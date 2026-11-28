#!/usr/bin/env python3
"""Validation locale et présélection prudente d'archives Google Takeout Gmail.

Le script n'effectue aucun accès réseau. Il ne modifie ni les ZIP sources ni les
paramètres des comptes. Les MBOX sont copiés temporairement pour le parseur
standard Python, puis supprimés à la fermeture du dossier temporaire.
"""

from __future__ import annotations

import argparse
import csv
import email
import email.policy
import email.utils
import hashlib
import html
import json
import mailbox
import math
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
import zlib
from collections import Counter
from datetime import datetime, timezone
from email.header import decode_header, make_header
from email.message import Message
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Iterable


MAILBOX_ID_PATTERN = re.compile(r"GMAIL_(?:0[1-9]|[1-9][0-9]+)")
CLASSES = (
    "CONFIRMED_ACCOUNT",
    "PROBABLE_ACCOUNT",
    "NEWSLETTER_ONLY",
    "SERVICE_NOTIFICATION",
    "REVIEW_REQUIRED",
    "FALSE_POSITIVE",
)
MAX_MEMBER_LISTED = 100_000
BODY_TEXT_LIMIT = 256_000

CONFIRMED = [
    r"\b(?:your )?account (?:has been|was) created\b",
    r"\baccount creation (?:is )?complete\b",
    r"\bregistration (?:is )?(?:complete|completed|confirmed|successful)\b",
    r"\byou(?:'|’)re now registered\b",
    r"\byour (?:email|e-mail)(?: address)? (?:has been|was) verified\b",
    r"\baccount (?:is now )?activated\b",
    r"\bvotre compte (?:a ete cree|est actif|est active|a ete active)\b",
    r"\binscription (?:est )?(?:confirmee|terminee|validee)\b",
    r"\b(?:adresse )?(?:e-mail|email) (?:a ete|est) verifiee\b",
    r"\btu cuenta ha sido creada\b|\bregistro completado\b|\bcuenta activada\b",
    r"\bcorreo electronico (?:ha sido )?verificado\b",
    r"\bil tuo account e stato creato\b|\bregistrazione completata\b|\baccount attivato\b",
    r"\bindirizzo email (?:e stato )?verificato\b",
    r"\bsua conta foi criada\b|\bcadastro concluido\b|\bconta ativada\b",
    r"\b(endereco )?de email (?:foi )?verificado\b",
    r"\bkonto wurde erstellt\b|\bregistrierung abgeschlossen\b|\bkonto aktiviert\b",
    r"\be-mail-adresse wurde verifiziert\b",
    r"\baccount is aangemaakt\b|\bregistratie voltooid\b|\baccount geactiveerd\b",
    r"\be-mailadres is geverifieerd\b",
]
VERIFY_REQUEST = [
    r"\b(?:please )?(?:verify|confirm) your (?:email|e-mail)(?: address)?\b",
    r"\b(?:activate|confirm) your account\b",
    r"\bcomplete your registration\b",
    r"\bveuillez (?:verifier|confirmer) votre (?:adresse )?(?:e-mail|email)\b",
    r"\bconfirmez votre compte\b|\bterminez votre inscription\b",
    r"\bverifica (?:tu )?correo electronico\b|\bconfirma tu cuenta\b",
    r"\bverifica il tuo indirizzo email\b|\bconferma il tuo account\b",
    r"\bverifique seu endereco de email\b|\bconfirme sua conta\b",
    r"\bverify your e-mail address\b|\bconfirm your registration\b",
]
WELCOME = [
    r"\bwelcome to\b|\bwelcome aboard\b|\bthanks for joining\b",
    r"\bgetting started with\b|\blet.s get started\b",
    r"\bbienvenue (?:chez|sur|dans)\b|\bmerci de nous rejoindre\b",
    r"\bbienvenido a\b|\bgracias por unirte\b",
    r"\bbenvenuto (?:a|in)\b|\bgrazie per esserti iscritto\b",
    r"\bbem-vindo\b|\bobrigado por se cadastrar\b",
    r"\bwillkommen bei\b|\bdanke fur deine anmeldung\b",
    r"\bwelkom bij\b|\bdank voor je aanmelding\b",
]
NEWSLETTER = [
    r"\bnewsletter\b|\bmailing list\b|\bmailing-list\b",
    r"\bbulletin d.information\b|\blettre d.information\b",
    r"\bboletin informativo\b|\bnotiziario\b|\bnewsletter\b",
    r"\babmelden\b|\bunsubscribe\b|\bunsubscribe from\b",
    r"\bmanage (?:your )?(?:email )?preferences\b|\bsubscription preferences\b",
]
NOTIFICATION = [
    r"\bpassword reset\b|\breset your password\b|\bpassword changed\b",
    r"\border (?:confirmation|receipt|shipped|delivered)\b|\bshipping update\b",
    r"\bpayment (?:receipt|confirmation|failed|received)\b|\binvoice\b|\breceipt\b",
    r"\bsecurity alert\b|\bsign-in alert\b|\bnew login\b|\bnew device\b",
    r"\bvotre commande\b|\bconfirmation de paiement\b|\bmot de passe\b",
    r"\bfacture\b|\bcolis (?:expedie|livre)\b|\balerte de securite\b",
    r"\bpedido enviado\b|\bconfirmacion de pago\b|\brestablecer contrasena\b",
    r"\bordine spedito\b|\bconferma di pagamento\b|\breimpostare la password\b",
    r"\bpedido enviado\b|\bconfirmacao de pagamento\b|\bredefinir senha\b",
    r"\bbestellung versandt\b|\bzahlung bestaetigt\b|\bpasswort zuruecksetzen\b",
]


def compile_group(patterns: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(pattern, re.IGNORECASE) for pattern in patterns]


RX_CONFIRMED = compile_group(CONFIRMED)
RX_VERIFY = compile_group(VERIFY_REQUEST)
RX_WELCOME = compile_group(WELCOME)
RX_NEWSLETTER = compile_group(NEWSLETTER)
RX_NOTIFICATION = compile_group(NOTIFICATION)


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    return "".join(char for char in value if not unicodedata.combining(char)).lower()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_member_name(name: str) -> bool:
    posix = PurePosixPath(name)
    windows = PureWindowsPath(name)
    return not (
        posix.is_absolute()
        or windows.is_absolute()
        or bool(windows.drive)
        or ".." in posix.parts
        or ".." in windows.parts
        or "\x00" in name
    )


def zip_member_report(info: zipfile.ZipInfo) -> dict[str, Any]:
    is_symlink = ((info.external_attr >> 16) & 0o170000) == 0o120000
    return {
        "name": info.filename,
        "size_bytes": info.file_size,
        "compressed_bytes": info.compress_size,
        "is_mbox": info.filename.lower().endswith(".mbox"),
        "encrypted": bool(info.flag_bits & 0x1),
        "unsafe_path": not safe_member_name(info.filename),
        "symlink": is_symlink,
    }


def inspect_mbox_file(path: Path, max_total_gib: float) -> dict[str, Any]:
    result: dict[str, Any] = {
        "archive_path": str(path),
        "archive_name": path.name,
        "source_type": "MBOX autonome",
        "sha256": "",
        "status": "ERROR",
        "crc_checked": False,
        "mbox_structure_checked": False,
        "message_separator_count": 0,
        "errors": [],
        "warnings": ["MBOX autonome : contrôle CRC non applicable; validation par empreinte SHA-256 et séparateurs MBOX."],
        "members": [],
        "mbox_count": 1,
        "uncompressed_total_bytes": 0,
    }
    if not path.is_file():
        result["errors"].append("Fichier MBOX introuvable ou non ordinaire.")
        return result
    try:
        size = path.stat().st_size
        result["uncompressed_total_bytes"] = size
        result["members"] = [{
            "name": path.name,
            "size_bytes": size,
            "compressed_bytes": size,
            "is_mbox": True,
            "encrypted": False,
            "unsafe_path": False,
            "symlink": False,
        }]
        if size == 0:
            result["errors"].append("Fichier MBOX vide.")
        if size > max_total_gib * (1024**3):
            result["errors"].append(
                f"Taille supérieure à la limite de {max_total_gib:g} Gio."
            )
        result["sha256"] = sha256_file(path)
        with path.open("rb") as source:
            first_line = source.readline(65536)
            if not first_line.startswith(b"From "):
                result["errors"].append("Le fichier ne commence pas par un séparateur MBOX « From ».")
            else:
                separators = 1
                for line in source:
                    if line.startswith(b"From "):
                        separators += 1
                result["message_separator_count"] = separators
                result["mbox_structure_checked"] = True
    except (OSError, EOFError) as exc:
        result["errors"].append(f"Lecture MBOX impossible: {type(exc).__name__}: {exc}")
    result["status"] = "VALID" if not result["errors"] else "INVALID"
    return result


def inspect_archive(path_value: str, verify_crc: bool, max_total_gib: float) -> dict[str, Any]:
    path = Path(path_value).expanduser().resolve()
    if path.suffix.lower() == ".mbox":
        return inspect_mbox_file(path, max_total_gib)
    result: dict[str, Any] = {
        "archive_path": str(path),
        "archive_name": path.name,
        "sha256": "",
        "status": "ERROR",
        "crc_checked": False,
        "errors": [],
        "warnings": [],
        "members": [],
        "mbox_count": 0,
        "uncompressed_total_bytes": 0,
    }
    if not path.is_file():
        result["errors"].append("Fichier introuvable ou non ordinaire.")
        return result
    try:
        result["sha256"] = sha256_file(path)
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if len(infos) > MAX_MEMBER_LISTED:
                result["errors"].append(f"Trop d'entrées ZIP ({len(infos)}).")
            if not infos:
                result["errors"].append("Archive vide.")
            result["members"] = [zip_member_report(info) for info in infos[:MAX_MEMBER_LISTED]]
            result["mbox_count"] = sum(member["is_mbox"] for member in result["members"])
            total = sum(info.file_size for info in infos)
            result["uncompressed_total_bytes"] = total
            if total > max_total_gib * (1024**3):
                result["errors"].append(
                    f"Taille décompressée déclarée supérieure à la limite de {max_total_gib:g} Gio."
                )
            unsafe = [member["name"] for member in result["members"] if member["unsafe_path"] or member["symlink"]]
            if unsafe:
                result["errors"].append("Chemin absolu, traversée de dossier ou lien symbolique détecté.")
            if any(member["encrypted"] for member in result["members"]):
                result["errors"].append("Au moins une entrée est chiffrée; elle ne sera pas traitée.")
            names = [member["name"] for member in result["members"]]
            duplicates = sorted(name for name, count in Counter(names).items() if count > 1)
            if duplicates:
                result["errors"].append("Noms d'entrées ZIP dupliqués détectés.")
            if result["mbox_count"] == 0:
                result["errors"].append("Aucun fichier .mbox trouvé dans cette archive.")
            if verify_crc and not result["errors"]:
                bad_member = archive.testzip()
                result["crc_checked"] = True
                if bad_member:
                    result["errors"].append(f"Échec CRC sur l'entrée {bad_member!r}.")
            elif not verify_crc:
                result["warnings"].append(
                    "CRC non vérifiés pour toutes les entrées; l'analyse vérifiera les MBOX lus."
                )
    except (OSError, EOFError, zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error) as exc:
        result["errors"].append(f"Lecture ZIP impossible: {type(exc).__name__}: {exc}")
    result["status"] = "VALID" if not result["errors"] else "INVALID"
    return result


def decoded_header(value: Any) -> str:
    if value is None:
        return ""
    try:
        return str(make_header(decode_header(str(value))))
    except (LookupError, UnicodeError, ValueError):
        return str(value)


def plain_text(message: Message, counters: Counter[str]) -> str:
    chunks: list[str] = []
    used = 0
    parts: Iterable[Message] = message.walk() if message.is_multipart() else (message,)
    for part in parts:
        if part.get_content_maintype() == "multipart":
            continue
        if part.get_content_disposition() == "attachment":
            counters["attachment_parts_skipped"] += 1
            continue
        content_type = part.get_content_type().lower()
        if content_type not in ("text/plain", "text/html"):
            counters["non_text_parts_skipped"] += 1
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            raw = part.get_payload()
            if isinstance(raw, str):
                text_value = raw
            else:
                continue
        else:
            charset = part.get_content_charset() or "utf-8"
            try:
                text_value = payload[:BODY_TEXT_LIMIT].decode(charset, errors="replace")
            except LookupError:
                counters["unsupported_encodings"] += 1
                text_value = payload[:BODY_TEXT_LIMIT].decode("utf-8", errors="replace")
            if "\ufffd" in text_value:
                counters["decode_replacements"] += 1
        if content_type == "text/html":
            text_value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text_value)
            text_value = re.sub(r"(?s)<[^>]+>", " ", text_value)
            text_value = html.unescape(text_value)
        remaining = BODY_TEXT_LIMIT - used
        if remaining <= 0:
            counters["body_truncations"] += 1
            break
        piece = text_value[:remaining]
        chunks.append(piece)
        used += len(piece)
        if len(text_value) > len(piece):
            counters["body_truncations"] += 1
    return "\n".join(chunks)


def redact_subject(subject: str) -> str:
    value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[adresse masquée]", subject)
    value = re.sub(r"https?://\S+|www\.\S+", "[lien masqué]", value, flags=re.IGNORECASE)
    value = re.sub(r"\b\d{4,}\b", "[numéro masqué]", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value[:240]


def sender_domain(message: Message) -> str:
    address = email.utils.parseaddr(decoded_header(message.get("From")))[1]
    if "@" not in address:
        return ""
    return address.rsplit("@", 1)[1].strip().rstrip(".").lower()


def message_has_spam_label(message: Message) -> bool:
    label_headers = message.get_all("X-Gmail-Labels", []) + message.get_all("X-GM-LABELS", [])
    labels = normalized(" ".join(str(value) for value in label_headers)).replace("\\", "/")
    return bool(re.search(r"(?:^|[,;/\s])(?:spam|junk|courrier indesirable)(?:$|[,;/\s])", labels))


def mbox_member_is_spam_folder(member_name: str) -> bool:
    normalized_path = member_name.replace("\\", "/")
    path = PurePosixPath(normalized_path)
    segments = [normalized(path.stem)] + [normalized(part) for part in path.parts[:-1]]
    return any(segment in {"spam", "junk", "courrier indesirable"} for segment in segments)


def message_date(message: Message) -> str:
    try:
        value = email.utils.parsedate_to_datetime(str(message.get("Date", "")))
        if value is None:
            return ""
        # Garder le jour indiqué par l'en-tête; une conversion UTC pourrait le décaler.
        return value.date().isoformat()
    except (TypeError, ValueError, OverflowError):
        return ""


def message_signals(message: Message, body: str) -> tuple[str | None, str, str]:
    subject = decoded_header(message.get("Subject"))
    subject_search = normalized(subject)
    body_search = normalized(body)
    searchable = subject_search + "\n" + body_search
    has_confirmed = any(pattern.search(searchable) for pattern in RX_CONFIRMED)
    has_verify = any(pattern.search(searchable) for pattern in RX_VERIFY)
    has_welcome = any(pattern.search(searchable) for pattern in RX_WELCOME)
    newsletter_in_subject = any(pattern.search(subject_search) for pattern in RX_NEWSLETTER)
    newsletter_in_body = any(pattern.search(body_search) for pattern in RX_NEWSLETTER)
    has_list_metadata = (
        bool(message.get("List-Unsubscribe"))
        or bool(message.get("List-Id"))
        or str(message.get("Precedence", "")).lower().strip() == "bulk"
    )
    has_newsletter = newsletter_in_subject or newsletter_in_body or has_list_metadata
    has_notification = any(pattern.search(searchable) for pattern in RX_NOTIFICATION)

    if has_confirmed and (has_newsletter or has_notification):
        return (
            "REVIEW_REQUIRED",
            "signal de confirmation mêlé à des indices de lettre d'information ou de notification; le contexte doit être vérifié",
            "indices contradictoires de confirmation et de message collectif ou automatique",
        )
    if has_confirmed:
        return (
            "CONFIRMED_ACCOUNT",
            "preuve explicite de création, d'activation ou de vérification terminée détectée",
            "signal explicite de création/activation/vérification terminée",
        )
    if has_verify:
        return (
            "REVIEW_REQUIRED",
            "demande de vérification ou d'activation détectée; elle ne prouve pas que l'étape a été achevée",
            "demande de vérification/activation en attente",
        )
    if newsletter_in_subject:
        return (
            "NEWSLETTER_ONLY",
            "l'objet identifie une lettre d'information ou une liste; aucune preuve explicite de création de compte",
            "objet de lettre d'information ou de liste de diffusion",
        )
    if has_welcome and (has_newsletter or has_notification):
        return (
            "REVIEW_REQUIRED",
            "message de bienvenue mêlé à des indices de lettre d'information ou de notification; le contexte doit être vérifié",
            "bienvenue et indices de message collectif ou automatique mêlés",
        )
    if has_welcome:
        return (
            "PROBABLE_ACCOUNT",
            "message de bienvenue ou de démarrage détecté sans preuve définitive de création",
            "accueil/intégration sans confirmation définitive",
        )
    if has_notification:
        return (
            "SERVICE_NOTIFICATION",
            "notification transactionnelle ou automatique détectée; elle ne prouve pas la création d'un compte",
            "notification transactionnelle/automatique",
        )
    if has_newsletter:
        return (
            "NEWSLETTER_ONLY",
            "indices de liste de diffusion ou de désabonnement; aucun indice explicite de création de compte",
            "abonnement ou message de liste de diffusion",
        )
    return (None, "", "")


def local_message_hash(message: Message) -> str:
    try:
        raw = message.as_bytes(policy=email.policy.default)
    except (LookupError, UnicodeError, ValueError):
        raw = str(message).encode("utf-8", errors="replace")
    return hashlib.sha256(raw).hexdigest()


def parse_archive_assignment(value: list[list[str]]) -> list[tuple[str, Path]]:
    assignments: list[tuple[str, Path]] = []
    for raw_id, raw_path in value:
        mailbox_id = raw_id.upper()
        if not MAILBOX_ID_PATTERN.fullmatch(mailbox_id):
            raise ValueError(f"Identifiant neutre invalide : {raw_id!r}; utiliser le format GMAIL_01, GMAIL_02, etc.")
        assignments.append((mailbox_id, Path(raw_path).expanduser().resolve()))
    if not assignments:
        raise ValueError("Fournir au moins une archive avec --boite GMAIL_XX chemin.zip.")
    return assignments


def validation_map(manifest_path: Path, assignments: list[tuple[str, Path]]) -> dict[str, dict[str, Any]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("archives"), list):
        raise ValueError("Le rapport de validation doit contenir une liste `archives`.")
    by_path: dict[str, dict[str, Any]] = {}
    for item in manifest["archives"]:
        if not isinstance(item, dict) or not isinstance(item.get("archive_path"), str):
            raise ValueError("Entrée d'archive invalide dans le rapport de validation.")
        item_path = str(Path(item["archive_path"]).resolve())
        if item_path in by_path:
            raise ValueError("Le rapport de validation contient une archive en double.")
        by_path[item_path] = item
    verified: dict[str, dict[str, Any]] = {}
    for mailbox_id, path in assignments:
        item = by_path.get(str(path))
        if not item:
            raise ValueError(f"Archive absente du rapport de validation: {path.name}")
        is_valid_zip = bool(item.get("crc_checked"))
        is_valid_mbox = bool(item.get("mbox_structure_checked"))
        if item.get("status") != "VALID" or not (is_valid_zip or is_valid_mbox):
            raise ValueError(f"Validation complète de l'archive ZIP ou de la structure MBOX requise pour {path.name}.")
        if sha256_file(path) != item.get("sha256"):
            raise ValueError(f"L'archive a changé depuis sa validation: {path.name}")
        verified[f"{mailbox_id}|{path}"] = item
    return verified


FIELDS = [
    "service_name", "domain", "service_key", "mailbox_id", "classification", "confidence",
    "evidence_type", "evidence_date", "first_evidence_date", "estimated_registration_date",
    "sender_domain", "subject_redacted", "message_hash_or_local_id", "source_archive",
    "source_archive_sha256", "source_mbox", "rationale", "manual_verification_required",
    "false_positive_rationale",
]


def write_csv(path: Path, fields: list[str], rows: Iterable[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def process_mbox_file(
    mbox_path: Path,
    mailbox_id: str,
    source_archive: str,
    source_mbox: str,
    source_archive_sha256: str,
    rows: list[dict[str, Any]],
    counters: Counter[str],
    class_counts: Counter[str],
    mailbox_class_counts: dict[str, Counter[str]],
    seen_message: set[tuple[str, str]],
) -> None:
    mbox = mailbox.mbox(str(mbox_path), create=False)
    try:
        for _, message in mbox.iteritems():
            counters["messages_read"] += 1
            msg_hash = local_message_hash(message)
            dedupe_key = (mailbox_id, msg_hash)
            if dedupe_key in seen_message:
                counters["duplicate_messages_skipped"] += 1
                continue
            seen_message.add(dedupe_key)
            body = plain_text(message, counters)
            classification, rationale, evidence_type = message_signals(message, body)
            if classification is None:
                counters["messages_without_signal_skipped"] += 1
                continue
            domain = sender_domain(message)
            if not domain:
                classification = "REVIEW_REQUIRED"
                rationale += "; domaine d'expéditeur indisponible, attribution à vérifier"
            if mbox_member_is_spam_folder(source_mbox) or message_has_spam_label(message):
                classification = "REVIEW_REQUIRED"
                rationale += "; message associé à une étiquette Spam, classement automatique suspendu"
            date = message_date(message)
            confidence = {
                "CONFIRMED_ACCOUNT": "Élevée pour le signal textuel; vérification humaine requise",
                "PROBABLE_ACCOUNT": "Moyenne",
                "NEWSLETTER_ONLY": "Élevée pour le signal de liste",
                "SERVICE_NOTIFICATION": "Élevée pour le signal de notification",
                "REVIEW_REQUIRED": "Faible, examen manuel requis",
                "FALSE_POSITIVE": "À confirmer manuellement",
            }[classification]
            rows.append({
                "service_name": domain or "Domaine inconnu",
                "domain": domain,
                "service_key": domain,
                "mailbox_id": mailbox_id,
                "classification": classification,
                "confidence": confidence,
                "evidence_type": evidence_type,
                "evidence_date": date,
                "first_evidence_date": date,
                "estimated_registration_date": "",
                "sender_domain": domain,
                "subject_redacted": redact_subject(decoded_header(message.get("Subject"))),
                "message_hash_or_local_id": msg_hash,
                "source_archive": source_archive,
                "source_archive_sha256": source_archive_sha256,
                "source_mbox": source_mbox,
                "rationale": rationale + "; service_name/domain est provisoire (domaine de l'expéditeur, propriété non vérifiée)",
                "manual_verification_required": "oui",
                "false_positive_rationale": "",
            })
            class_counts[classification] += 1
            mailbox_class_counts[mailbox_id][classification] += 1
            counters["candidate_evidence_rows"] += 1
    finally:
        mbox.close()


def analyze(assignments: list[tuple[str, Path]], manifest_path: Path, output_root: Path, max_mbox_gib: float) -> Path:
    if not math.isfinite(max_mbox_gib) or max_mbox_gib <= 0:
        raise ValueError("La limite --limite-mbox-gio doit être un nombre fini supérieur à zéro.")
    validated = validation_map(manifest_path, assignments)
    run_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / f"audit_{run_stamp}"
    run_dir.mkdir(parents=True, exist_ok=False)
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    counters: Counter[str] = Counter()
    class_counts: Counter[str] = Counter()
    mailbox_ids = sorted(
        {mailbox_id for mailbox_id, _ in assignments},
        key=lambda mailbox_id: int(mailbox_id.split("_", 1)[1]),
    )
    mailbox_class_counts: dict[str, Counter[str]] = {mailbox_id: Counter() for mailbox_id in mailbox_ids}
    seen_message: set[tuple[str, str]] = set()
    source_archives = []
    max_mbox_bytes = max_mbox_gib * (1024**3)

    for mailbox_id, archive_path in assignments:
        validation_item = validated[f"{mailbox_id}|{archive_path}"]
        source_archives.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                                "source_archive_sha256": validation_item["sha256"]})
        if archive_path.suffix.lower() == ".mbox":
            counters["mbox_files_seen"] += 1
            try:
                if archive_path.stat().st_size > max_mbox_bytes:
                    errors.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                                   "source_mbox": archive_path.name,
                                   "error": f"MBOX au-delà de la limite de {max_mbox_gib:g} Gio; ignoré."})
                    continue
                with tempfile.TemporaryDirectory(prefix="gmail-audit-") as temp_dir:
                    temp_mbox = Path(temp_dir) / "source.mbox"
                    shutil.copyfile(archive_path, temp_mbox)
                    process_mbox_file(
                        temp_mbox, mailbox_id, archive_path.name, archive_path.name,
                        validation_item["sha256"], rows, counters, class_counts,
                        mailbox_class_counts, seen_message,
                    )
            except (OSError, EOFError, ValueError, mailbox.Error, RuntimeError) as exc:
                errors.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                               "source_mbox": archive_path.name,
                               "error": f"Erreur de lecture MBOX: {type(exc).__name__}: {exc}"})
                counters["mbox_errors"] += 1
            continue
        try:
            with zipfile.ZipFile(archive_path, "r") as archive:
                mbox_infos = [info for info in archive.infolist() if info.filename.lower().endswith(".mbox")]
                if not mbox_infos:
                    errors.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                                   "source_mbox": "", "error": "Aucun MBOX dans une archive validée."})
                for info in mbox_infos:
                    counters["mbox_files_seen"] += 1
                    if info.file_size > max_mbox_bytes:
                        errors.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                                       "source_mbox": info.filename,
                                       "error": f"MBOX au-delà de la limite de {max_mbox_gib:g} Gio; ignoré."})
                        continue
                    try:
                        with tempfile.TemporaryDirectory(prefix="gmail-audit-") as temp_dir:
                            temp_mbox = Path(temp_dir) / "source.mbox"
                            with archive.open(info, "r") as source, temp_mbox.open("wb") as target:
                                shutil.copyfileobj(source, target, length=1024 * 1024)
                            process_mbox_file(
                                temp_mbox, mailbox_id, archive_path.name, info.filename,
                                validation_item["sha256"], rows, counters, class_counts,
                                mailbox_class_counts, seen_message,
                            )
                    except (OSError, EOFError, ValueError, mailbox.Error, zipfile.BadZipFile,
                            RuntimeError, NotImplementedError, zlib.error) as exc:
                        errors.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                                       "source_mbox": info.filename,
                                       "error": f"Erreur de lecture MBOX: {type(exc).__name__}: {exc}"})
                        counters["mbox_errors"] += 1
        except (OSError, EOFError, zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error) as exc:
            errors.append({"mailbox_id": mailbox_id, "source_archive": archive_path.name,
                           "source_mbox": "", "error": f"Erreur d'archive: {type(exc).__name__}: {exc}"})

    earliest_by_service: dict[str, str] = {}
    for row in rows:
        key = row["service_key"]
        date = row["evidence_date"]
        if key and date and (key not in earliest_by_service or date < earliest_by_service[key]):
            earliest_by_service[key] = date
    for row in rows:
        row["first_evidence_date"] = earliest_by_service.get(row["service_key"], "")
    rows.sort(key=lambda row: (row["service_key"], row["mailbox_id"], row["evidence_date"], row["message_hash_or_local_id"]))
    write_csv(run_dir / "inventaire_preliminaire.csv", FIELDS, rows)
    review_rows = [row for row in rows if row["classification"] == "REVIEW_REQUIRED"]
    write_csv(run_dir / "file_examen_manuel.csv", FIELDS, review_rows)
    write_csv(run_dir / "modele_faux_positifs.csv", FIELDS, [])
    with (run_dir / "journal_traitement.json").open("w", encoding="utf-8") as target:
        json.dump({
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "mode": "local_uniquement",
            "archives": source_archives,
            "counts_by_classification": {name: class_counts.get(name, 0) for name in CLASSES},
            "counts_by_mailbox": {
                mailbox_id: {name: mailbox_class_counts[mailbox_id].get(name, 0) for name in CLASSES}
                for mailbox_id in mailbox_ids
            },
            "unique_sender_domain_keys": len({row["service_key"] for row in rows if row["service_key"]}),
            "candidate_evidence_date_range": {
                "first_message_date": min((row["evidence_date"] for row in rows if row["evidence_date"]), default=""),
                "last_message_date": max((row["evidence_date"] for row in rows if row["evidence_date"]), default=""),
                "coverage": "messages candidats datés seulement; ne décrit pas toute la boîte",
            },
            "counters": dict(counters),
            "processing_errors": errors,
            "limitations": [
                "La présélection repose sur des mots-clés et n'est pas une preuve définitive.",
                "Le domaine d'expéditeur sert de clé provisoire; son lien avec un service n'est pas vérifié en ligne.",
                "Un domaine d'infrastructure partagé peut regrouper plusieurs services; vérifier manuellement chaque attribution.",
                "Les expressions de recherche sont limitées aux variantes codées; des faux négatifs et des correspondances dans des citations ou pieds de page restent possibles.",
                "La limite de texte s'applique après décodage MIME; une partie texte exceptionnelle peut demander davantage de mémoire temporaire.",
                "Le masquage des sujets ne garantit pas l'effacement de tous les renseignements personnels; relire les rapports avant tout partage.",
                "Les dates d'inscription restent vides; la date du message est seulement une date de preuve observée.",
                "Aucun filtre automatique depuis 2020 n'est appliqué; toute date de création exige une preuve explicite.",
                "L'absence de courriel ne prouve pas l'absence d'un compte.",
                "Aucune recherche réseau ni téléversement du contenu n'a lieu.",
            ],
        }, target, ensure_ascii=False, indent=2)

    summary = [
        "# Résumé de présélection — audit Gmail",
        "",
        f"Exécution UTC : {datetime.now(timezone.utc).isoformat()}",
        f"Archives fournies : {len(assignments)}; fichiers MBOX repérés : {counters.get('mbox_files_seen', 0)}.",
        f"Domaines d'expéditeur provisoires distincts (toutes classes confondues) : {len({row['service_key'] for row in rows if row['service_key']})}.",
        f"Éléments candidats : {len(rows)}; cas ambigus classés REVIEW_REQUIRED : {len(review_rows)}.",
        "Chaque élément candidat nécessite une vérification humaine avant validation de l'inventaire.",
        "",
        "## Résultats par classe",
        "",
    ]
    summary.extend(f"- {name} : {class_counts.get(name, 0)}" for name in CLASSES)
    observed_dates = sorted(row["evidence_date"] for row in rows if row["evidence_date"])
    if observed_dates:
        summary.extend(["", f"Période des messages candidats datés : {observed_dates[0]} à {observed_dates[-1]} (dates des en-têtes, pas dates d'inscription)."])
    else:
        summary.extend(["", "Période des messages candidats : aucune date exploitable."])
    summary.extend(["", "## Résultats par boîte", ""])
    for mailbox_id in mailbox_ids:
        total = sum(mailbox_class_counts[mailbox_id].values())
        label = "archive non fournie lors de cette exécution" if not any(mid == mailbox_id for mid, _ in assignments) else f"{total} élément(s) candidat(s)"
        summary.append(f"- {mailbox_id} : {label}")
    summary.extend([
        "",
        "## Limites",
        "",
        "Cette présélection locale ne prouve pas à elle seule la création d'un compte. Les lettres d'information et notifications sont classées séparément; les cas ambigus restent à vérifier. Les domaines de l'expéditeur sont des clés provisoires et leur propriété n'a pas été vérifiée. Aucun filtre automatique depuis 2020 n'est appliqué. La date observée correspond au message, jamais à une date d'inscription déduite. L'absence de courriel ne prouve pas l'absence d'un compte.",
        "",
        f"Erreurs et messages ignorés : voir `journal_traitement.json` (erreurs de traitement : {len(errors)}).",
        "Aucune conclusion `FALSE_POSITIVE` n'est générée automatiquement; consigner les exclusions vérifiées dans `modele_faux_positifs.csv` avec une justification.",
    ])
    (run_dir / "resume.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return run_dir


def command_inspect(args: argparse.Namespace) -> int:
    if not math.isfinite(args.max_total_gib) or args.max_total_gib <= 0:
        raise ValueError("La limite --limite-totale-gio doit être un nombre fini supérieur à zéro.")
    archives = [inspect_archive(path, args.verify_crc, args.max_total_gib) for path in args.archives]
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "crc_verification_requested": args.verify_crc,
        "archives": archives,
    }
    rendered = json.dumps(manifest, ensure_ascii=False, indent=2)
    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        if report_path.exists():
            raise FileExistsError(f"Le rapport existe déjà; choisissez un nouveau nom : {report_path}")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(rendered + "\n", encoding="utf-8")
        print(f"Rapport de validation écrit : {report_path}")
    else:
        print(rendered)
    print("\nRésumé de validation :")
    for archive in archives:
        print(
            f"- {archive['archive_name']}: {archive['status']}; {len(archive['members'])} entrée(s); "
            f"{archive['mbox_count']} MBOX; "
            f"{'CRC vérifiés' if archive['crc_checked'] else 'structure MBOX vérifiée' if archive.get('mbox_structure_checked') else 'intégrité non vérifiée'}"
        )
        for error in archive["errors"]:
            print(f"  ERREUR : {error}")
        for warning in archive["warnings"]:
            print(f"  NOTE : {warning}")
        for member in archive["members"]:
            print(f"  - {member['name']} ({member['size_bytes']} octets)")
    return 0 if all(item["status"] == "VALID" for item in archives) else 2


def command_analyze(args: argparse.Namespace) -> int:
    assignments = parse_archive_assignment(args.archive)
    run_dir = analyze(assignments, Path(args.validation).expanduser().resolve(),
                      Path(args.output).expanduser().resolve(), args.max_mbox_gib)
    print(f"Présélection terminée. Rapports locaux : {run_dir}")
    return 0


class FrenchArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        translations = (
            ("unrecognized arguments:", "arguments inconnus :"),
            ("the following arguments are required:", "arguments obligatoires manquants :"),
            ("expected one argument", "une valeur est attendue"),
            ("expected 2 arguments", "deux valeurs sont attendues"),
            ("invalid choice:", "choix invalide :"),
            ("invalid float value:", "valeur numérique invalide :"),
        )
        for source, target in translations:
            message = message.replace(source, target)
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog} : erreur : {message}\n")


def configure_french_help(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-h", "--aide", "--help", action="help", help="Afficher cette aide puis quitter.")
    parser._positionals.title = "Arguments"
    parser._optionals.title = "Options"


def build_parser() -> argparse.ArgumentParser:
    parser = FrenchArgumentParser(
        description="Valider et présélectionner localement des ZIP ou MBOX Google Takeout.",
        add_help=False,
    )
    configure_french_help(parser)
    subparsers = parser.add_subparsers(
        dest="commande",
        required=True,
        metavar="{inspecter,analyser}",
        parser_class=FrenchArgumentParser,
    )
    inspect_parser = subparsers.add_parser(
        "inspecter", aliases=["inspect"], add_help=False,
        help="Lister et valider des ZIP sans extraire leurs fichiers.",
        description="Inventorier le contenu et vérifier l'intégrité des ZIP ou la structure des MBOX.",
    )
    configure_french_help(inspect_parser)
    inspect_parser.add_argument("archives", nargs="+", help="Chemin(s) vers ZIP ou MBOX Takeout explicitement fourni(s).")
    inspect_parser.add_argument("--verifier-crc", "--verify-crc", dest="verify_crc", action="store_true", help="Lire toutes les entrées pour vérifier leur CRC; recommandé avant analyse.")
    inspect_parser.add_argument("--limite-totale-gio", "--max-total-gib", dest="max_total_gib", metavar="LIMITE_GIO", type=float, default=100.0, help="Limite de taille décompressée totale (défaut : 100 Gio).")
    inspect_parser.add_argument("--rapport", "--report", dest="report", metavar="FICHIER_JSON", help="Fichier JSON local pour conserver l'inventaire et les empreintes.")
    inspect_parser.set_defaults(func=command_inspect)

    analyze_parser = subparsers.add_parser(
        "analyser", aliases=["analyze"], add_help=False,
        help="Présélectionner localement les MBOX validés.",
        description="Examiner localement les MBOX après validation complète des archives.",
    )
    configure_french_help(analyze_parser)
    analyze_parser.add_argument("--rapport-validation", "--validation", dest="validation", metavar="FICHIER_JSON", required=True, help="JSON produit par inspecter; CRC requis pour les ZIP, structure vérifiée pour les MBOX autonomes.")
    analyze_parser.add_argument("--boite", "--archive", dest="archive", nargs=2, action="append", metavar=("GMAIL_XX", "ZIP_OU_MBOX"), required=True,
                                help="Association entre identifiant neutre de boîte et chemin ZIP; option répétable.")
    analyze_parser.add_argument("--sortie", "--output", dest="output", metavar="DOSSIER", default="rapports", help="Dossier local de rapports (défaut : rapports).")
    analyze_parser.add_argument("--limite-mbox-gio", "--max-mbox-gib", dest="max_mbox_gib", metavar="LIMITE_GIO", type=float, default=100.0, help="Taille maximale d'un MBOX (défaut : 100 Gio).")
    analyze_parser.set_defaults(func=command_analyze)
    return parser


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
