"""
Seed script: populate drug_master with 2000+ entries.

Data source: WHO Essential Medicines List (24th edition, 2023) + widely
published Indian generic drug compendiums. All generic names and strengths
are in the public domain; brand names used are representative examples only.

Usage:
    python -m scripts.seed_drugs          (from kaagazy-backend/)
"""

from __future__ import annotations

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from uuid import uuid4
from sqlalchemy.exc import IntegrityError

from app.core.db import SessionLocal, engine
from app.core.db import Base
from app.modules.prescription.models import DrugMaster  # noqa: F401 – ensures table exists

Base.metadata.create_all(bind=engine)

# ─────────────────────────────────────────────────────────────────────────────
# Data definition
# Each tuple: (generic_name, brand_name, manufacturer, is_controlled,
#              [(strength, drug_type, unit), ...])
# ─────────────────────────────────────────────────────────────────────────────

T  = "tablet"
C  = "capsule"
L  = "liquid"
IN = "injection"
TP = "topical"

DRUGS: list[tuple[str, str, str, bool, list[tuple[str, str, str]]]] = [

    # ── Analgesics / Antipyretics ─────────────────────────────────────────────
    ("Paracetamol", "Calpol", "GSK", False, [
        ("125mg", T, "mg"), ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("650mg", T, "mg"), ("1000mg", T, "mg"),
        ("125mg/5ml", L, "mg"), ("250mg/5ml", L, "mg"),
        ("150mg/ml", IN, "mg"),
    ]),
    ("Ibuprofen", "Brufen", "Abbott", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"), ("600mg", T, "mg"), ("800mg", T, "mg"),
        ("100mg/5ml", L, "mg"), ("400mg/ml", IN, "mg"),
    ]),
    ("Diclofenac", "Voveran", "Novartis", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("75mg", T, "mg"), ("100mg", T, "mg"),
        ("25mg/ml", IN, "mg"), ("1%", TP, "%"),
    ]),
    ("Aspirin", "Ecosprin", "USV", False, [
        ("75mg", T, "mg"), ("150mg", T, "mg"), ("325mg", T, "mg"), ("500mg", T, "mg"),
    ]),
    ("Naproxen", "Naprosyn", "Roche", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"), ("550mg", T, "mg"),
    ]),
    ("Mefenamic Acid", "Meftal", "Blue Cross", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"), ("50mg/5ml", L, "mg"),
    ]),
    ("Ketorolac", "Toradol", "Roche", False, [
        ("10mg", T, "mg"), ("30mg/ml", IN, "mg"),
    ]),
    ("Aceclofenac", "Hifenac", "Intas", False, [
        ("100mg", T, "mg"), ("200mg", T, "mg"), ("1.5%", TP, "%"),
    ]),
    ("Nimesulide", "Nise", "Dr Reddy's", False, [
        ("100mg", T, "mg"), ("50mg/5ml", L, "mg"),
    ]),
    ("Celecoxib", "Celebrex", "Pfizer", False, [
        ("100mg", C, "mg"), ("200mg", C, "mg"), ("400mg", C, "mg"),
    ]),
    ("Etoricoxib", "Arcoxia", "MSD", False, [
        ("60mg", T, "mg"), ("90mg", T, "mg"), ("120mg", T, "mg"),
    ]),
    ("Piroxicam", "Dolonex", "Pfizer", False, [
        ("10mg", C, "mg"), ("20mg", C, "mg"), ("20mg/ml", IN, "mg"),
    ]),
    ("Indomethacin", "Indocap", "Jagsonpal", False, [
        ("25mg", C, "mg"), ("50mg", C, "mg"), ("75mg SR", C, "mg"),
    ]),
    ("Tramadol", "Ultracet", "Janssen", True, [
        ("50mg", C, "mg"), ("100mg", C, "mg"), ("100mg/2ml", IN, "mg"),
        ("50mg/5ml", L, "mg"),
    ]),
    ("Morphine", "MS Contin", "Purdue", True, [
        ("10mg", T, "mg"), ("15mg", T, "mg"), ("30mg", T, "mg"),
        ("10mg/ml", IN, "mg"), ("2mg/ml", IN, "mg"),
    ]),
    ("Codeine", "Codalgin", "Pfizer", True, [
        ("15mg", T, "mg"), ("30mg", T, "mg"), ("60mg", T, "mg"),
        ("25mg/5ml", L, "mg"),
    ]),
    ("Fentanyl", "Durogesic", "Janssen", True, [
        ("25mcg/hr", TP, "mcg"), ("50mcg/hr", TP, "mcg"), ("100mcg/hr", TP, "mcg"),
        ("50mcg/ml", IN, "mcg"),
    ]),
    ("Buprenorphine", "Subutex", "Reckitt", True, [
        ("0.2mg", T, "mg"), ("2mg", T, "mg"), ("8mg", T, "mg"),
        ("0.3mg/ml", IN, "mg"),
    ]),
    ("Tapentadol", "Tapal", "Sun Pharma", True, [
        ("50mg", T, "mg"), ("100mg", T, "mg"), ("150mg", T, "mg"), ("200mg", T, "mg"),
    ]),

    # ── Antibiotics – Penicillins ─────────────────────────────────────────────
    ("Amoxicillin", "Mox", "Ranbaxy", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"), ("1000mg", T, "mg"),
        ("125mg/5ml", L, "mg"), ("250mg/5ml", L, "mg"),
        ("250mg/vial", IN, "mg"), ("500mg/vial", IN, "mg"),
    ]),
    ("Amoxicillin + Clavulanate", "Augmentin", "GSK", False, [
        ("250mg/125mg", T, "mg"), ("500mg/125mg", T, "mg"), ("875mg/125mg", T, "mg"),
        ("200mg/28.5mg/5ml", L, "mg"), ("400mg/57mg/5ml", L, "mg"),
        ("1000mg/200mg", IN, "mg"),
    ]),
    ("Ampicillin", "Penbritin", "Beecham", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"),
        ("250mg/5ml", L, "mg"),
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"),
    ]),
    ("Cloxacillin", "Cloxin", "Cipla", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"),
        ("250mg/5ml", L, "mg"),
    ]),
    ("Piperacillin + Tazobactam", "Zosyn", "Wyeth", False, [
        ("2g/250mg", IN, "mg"), ("4g/500mg", IN, "mg"),
    ]),
    ("Phenoxymethylpenicillin", "Pen-V", "Cadila", False, [
        ("125mg", T, "mg"), ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("125mg/5ml", L, "mg"),
    ]),

    # ── Antibiotics – Cephalosporins ──────────────────────────────────────────
    ("Cephalexin", "Sporidex", "Ranbaxy", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"), ("1000mg", T, "mg"),
        ("125mg/5ml", L, "mg"), ("250mg/5ml", L, "mg"),
    ]),
    ("Cefixime", "Taxim-O", "Alkem", False, [
        ("100mg", T, "mg"), ("200mg", T, "mg"), ("400mg", T, "mg"),
        ("50mg/5ml", L, "mg"), ("100mg/5ml", L, "mg"),
    ]),
    ("Cefuroxime", "Zinnat", "GSK", False, [
        ("125mg", T, "mg"), ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("125mg/5ml", L, "mg"),
        ("750mg/vial", IN, "mg"), ("1.5g/vial", IN, "mg"),
    ]),
    ("Ceftriaxone", "Rocephin", "Roche", False, [
        ("250mg/vial", IN, "mg"), ("500mg/vial", IN, "mg"),
        ("1g/vial", IN, "mg"), ("2g/vial", IN, "mg"),
    ]),
    ("Cefpodoxime", "Cepodem", "Alkem", False, [
        ("100mg", T, "mg"), ("200mg", T, "mg"),
        ("40mg/5ml", L, "mg"), ("100mg/5ml", L, "mg"),
    ]),
    ("Cefdinir", "Omnicef", "Abbott", False, [
        ("300mg", C, "mg"), ("600mg", C, "mg"),
        ("125mg/5ml", L, "mg"), ("250mg/5ml", L, "mg"),
    ]),
    ("Cefotaxime", "Claforan", "Sanofi", False, [
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"), ("2g/vial", IN, "mg"),
    ]),
    ("Ceftazidime", "Fortum", "GSK", False, [
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"), ("2g/vial", IN, "mg"),
    ]),
    ("Cefazolin", "Ancef", "GSK", False, [
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"),
    ]),
    ("Cefoperazone + Sulbactam", "Magnamycin", "Pfizer", False, [
        ("1g/0.5g", IN, "mg"), ("2g/1g", IN, "mg"),
    ]),

    # ── Antibiotics – Macrolides ──────────────────────────────────────────────
    ("Azithromycin", "Zithromax", "Pfizer", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"), ("1000mg", T, "mg"),
        ("100mg/5ml", L, "mg"), ("200mg/5ml", L, "mg"),
        ("500mg/vial", IN, "mg"),
    ]),
    ("Erythromycin", "Erythrocin", "Abbott", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("125mg/5ml", L, "mg"), ("200mg/5ml", L, "mg"),
        ("500mg/vial", IN, "mg"),
    ]),
    ("Clarithromycin", "Klaricid", "Abbott", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("125mg/5ml", L, "mg"), ("250mg/5ml", L, "mg"),
        ("500mg/vial", IN, "mg"),
    ]),

    # ── Antibiotics – Fluoroquinolones ────────────────────────────────────────
    ("Ciprofloxacin", "Ciplox", "Cipla", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"), ("750mg", T, "mg"),
        ("200mg/100ml", IN, "mg"), ("400mg/200ml", IN, "mg"),
        ("0.3%", TP, "%"),
    ]),
    ("Levofloxacin", "Levaquin", "Ortho-McNeil", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"), ("750mg", T, "mg"),
        ("25mg/ml", IN, "mg"),
    ]),
    ("Ofloxacin", "Zanocin", "Sun Pharma", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"),
        ("200mg/100ml", IN, "mg"),
        ("0.3%", TP, "%"),
    ]),
    ("Norfloxacin", "Norflox", "Cipla", False, [
        ("400mg", T, "mg"), ("800mg", T, "mg"),
    ]),
    ("Moxifloxacin", "Avelox", "Bayer", False, [
        ("400mg", T, "mg"), ("400mg/250ml", IN, "mg"), ("0.5%", TP, "%"),
    ]),

    # ── Antibiotics – Others ──────────────────────────────────────────────────
    ("Metronidazole", "Flagyl", "Sanofi", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"), ("500mg", T, "mg"),
        ("200mg/5ml", L, "mg"),
        ("500mg/100ml", IN, "mg"),
        ("0.75%", TP, "%"),
    ]),
    ("Tinidazole", "Tiniba", "Zydus", False, [
        ("300mg", T, "mg"), ("500mg", T, "mg"), ("1000mg", T, "mg"),
    ]),
    ("Doxycycline", "Doxt", "Sun Pharma", False, [
        ("50mg", C, "mg"), ("100mg", C, "mg"),
        ("50mg/5ml", L, "mg"),
        ("100mg/vial", IN, "mg"),
    ]),
    ("Tetracycline", "Hostacycline", "Sanofi", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"),
        ("125mg/5ml", L, "mg"),
    ]),
    ("Chloramphenicol", "Enteromycetin", "Parke-Davis", False, [
        ("250mg", C, "mg"), ("500mg", C, "mg"),
        ("125mg/5ml", L, "mg"),
        ("1g/vial", IN, "mg"),
        ("0.5%", TP, "%"),
    ]),
    ("Vancomycin", "Vancocin", "Lilly", False, [
        ("125mg", C, "mg"), ("250mg", C, "mg"),
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"),
    ]),
    ("Gentamicin", "Garamycin", "Schering", False, [
        ("40mg/ml", IN, "mg"), ("80mg/2ml", IN, "mg"),
        ("0.3%", TP, "%"),
    ]),
    ("Amikacin", "Amikin", "Bristol-Myers", False, [
        ("100mg/2ml", IN, "mg"), ("250mg/2ml", IN, "mg"), ("500mg/2ml", IN, "mg"),
    ]),
    ("Tobramycin", "Tobi", "Novartis", False, [
        ("40mg/ml", IN, "mg"), ("300mg/5ml", L, "mg"), ("0.3%", TP, "%"),
    ]),
    ("Linezolid", "Zyvox", "Pfizer", False, [
        ("400mg", T, "mg"), ("600mg", T, "mg"),
        ("100mg/5ml", L, "mg"),
        ("2mg/ml", IN, "mg"),
    ]),
    ("Clindamycin", "Dalacin C", "Pfizer", False, [
        ("75mg", C, "mg"), ("150mg", C, "mg"), ("300mg", C, "mg"),
        ("75mg/5ml", L, "mg"),
        ("150mg/ml", IN, "mg"),
        ("1%", TP, "%"), ("2%", TP, "%"),
    ]),
    ("Nitrofurantoin", "Macrobid", "Procter & Gamble", False, [
        ("50mg", C, "mg"), ("100mg", C, "mg"),
        ("25mg/5ml", L, "mg"),
    ]),
    ("Trimethoprim + Sulfamethoxazole", "Bactrim", "Roche", False, [
        ("80mg/400mg", T, "mg"), ("160mg/800mg", T, "mg"),
        ("40mg/200mg/5ml", L, "mg"),
        ("80mg/400mg/5ml", IN, "mg"),
    ]),
    ("Meropenem", "Meronem", "AstraZeneca", False, [
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"),
    ]),
    ("Imipenem + Cilastatin", "Tienam", "MSD", False, [
        ("250mg/250mg", IN, "mg"), ("500mg/500mg", IN, "mg"),
    ]),
    ("Colistin", "Colomycin", "Forest Labs", False, [
        ("150mg/vial", IN, "mg"), ("1.5MIU", IN, "IU"),
    ]),
    ("Rifampicin", "Rimactane", "Novartis", False, [
        ("150mg", C, "mg"), ("300mg", C, "mg"), ("450mg", C, "mg"), ("600mg", C, "mg"),
        ("100mg/5ml", L, "mg"),
        ("300mg/vial", IN, "mg"),
    ]),
    ("Isoniazid", "Isokin", "Lupin", False, [
        ("100mg", T, "mg"), ("300mg", T, "mg"),
        ("50mg/5ml", L, "mg"),
    ]),
    ("Pyrazinamide", "Pyzina", "Macleods", False, [
        ("400mg", T, "mg"), ("500mg", T, "mg"), ("750mg", T, "mg"),
    ]),
    ("Ethambutol", "Myambutol", "Lederle", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"), ("800mg", T, "mg"),
    ]),
    ("Streptomycin", "Streptomycin", "Pfizer", False, [
        ("1g/vial", IN, "mg"),
    ]),

    # ── Antifungals ───────────────────────────────────────────────────────────
    ("Fluconazole", "Diflucan", "Pfizer", False, [
        ("50mg", C, "mg"), ("100mg", C, "mg"), ("150mg", C, "mg"), ("200mg", C, "mg"),
        ("50mg/5ml", L, "mg"), ("200mg/100ml", IN, "mg"),
    ]),
    ("Itraconazole", "Sporanox", "Janssen", False, [
        ("100mg", C, "mg"), ("200mg", C, "mg"), ("10mg/ml", L, "mg"),
    ]),
    ("Ketoconazole", "Nizoral", "Janssen", False, [
        ("200mg", T, "mg"), ("2%", TP, "%"), ("2% shampoo", TP, "%"),
    ]),
    ("Clotrimazole", "Canesten", "Bayer", False, [
        ("1%", TP, "%"), ("2%", TP, "%"), ("500mg pessary", TP, "mg"),
    ]),
    ("Miconazole", "Daktar", "Janssen", False, [
        ("2%", TP, "%"), ("400mg pessary", TP, "mg"),
    ]),
    ("Terbinafine", "Lamisil", "Novartis", False, [
        ("250mg", T, "mg"), ("1%", TP, "%"),
    ]),
    ("Nystatin", "Mycostatin", "BMS", False, [
        ("500000IU", T, "IU"), ("100000IU/ml", L, "IU"), ("100000IU/g", TP, "IU"),
    ]),
    ("Voriconazole", "Vfend", "Pfizer", False, [
        ("50mg", T, "mg"), ("200mg", T, "mg"),
        ("200mg/5ml", L, "mg"), ("200mg/vial", IN, "mg"),
    ]),
    ("Amphotericin B", "Fungizone", "BMS", False, [
        ("50mg/vial", IN, "mg"),
    ]),
    ("Caspofungin", "Cancidas", "MSD", False, [
        ("50mg/vial", IN, "mg"), ("70mg/vial", IN, "mg"),
    ]),

    # ── Antivirals ────────────────────────────────────────────────────────────
    ("Acyclovir", "Zovirax", "GSK", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"), ("800mg", T, "mg"),
        ("200mg/5ml", L, "mg"),
        ("250mg/vial", IN, "mg"), ("500mg/vial", IN, "mg"),
        ("5%", TP, "%"),
    ]),
    ("Valacyclovir", "Valtrex", "GSK", False, [
        ("500mg", T, "mg"), ("1000mg", T, "mg"),
    ]),
    ("Oseltamivir", "Tamiflu", "Roche", False, [
        ("30mg", C, "mg"), ("45mg", C, "mg"), ("75mg", C, "mg"),
        ("6mg/ml", L, "mg"),
    ]),
    ("Tenofovir", "Viread", "Gilead", False, [
        ("300mg", T, "mg"), ("25mg", T, "mg"),
    ]),
    ("Lamivudine", "Epivir", "ViiV Healthcare", False, [
        ("100mg", T, "mg"), ("150mg", T, "mg"), ("300mg", T, "mg"),
        ("10mg/ml", L, "mg"),
    ]),
    ("Efavirenz", "Stocrin", "MSD", False, [
        ("200mg", C, "mg"), ("600mg", T, "mg"),
    ]),
    ("Nevirapine", "Viramune", "Boehringer", False, [
        ("200mg", T, "mg"), ("400mg XR", T, "mg"), ("50mg/5ml", L, "mg"),
    ]),
    ("Zidovudine", "Retrovir", "ViiV Healthcare", False, [
        ("100mg", C, "mg"), ("300mg", T, "mg"),
        ("10mg/ml", L, "mg"), ("10mg/ml", IN, "mg"),
    ]),
    ("Ribavirin", "Rebetol", "Schering", False, [
        ("200mg", C, "mg"), ("400mg", C, "mg"), ("600mg", C, "mg"),
        ("40mg/ml", L, "mg"),
    ]),
    ("Sofosbuvir", "Sovaldi", "Gilead", False, [
        ("400mg", T, "mg"),
    ]),
    ("Daclatasvir", "Daklinza", "BMS", False, [
        ("30mg", T, "mg"), ("60mg", T, "mg"), ("90mg", T, "mg"),
    ]),

    # ── Antihypertensives – CCBs ──────────────────────────────────────────────
    ("Amlodipine", "Norvasc", "Pfizer", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),
    ("Nifedipine", "Adalat", "Bayer", False, [
        ("5mg", C, "mg"), ("10mg", C, "mg"), ("30mg XL", T, "mg"), ("60mg XL", T, "mg"),
    ]),
    ("Diltiazem", "Cardizem", "Abbott", False, [
        ("30mg", T, "mg"), ("60mg", T, "mg"), ("90mg", T, "mg"), ("120mg", T, "mg"),
        ("180mg SR", C, "mg"), ("240mg SR", C, "mg"),
        ("5mg/ml", IN, "mg"),
    ]),
    ("Verapamil", "Isoptin", "Abbott", False, [
        ("40mg", T, "mg"), ("80mg", T, "mg"), ("120mg", T, "mg"),
        ("240mg SR", T, "mg"), ("2.5mg/ml", IN, "mg"),
    ]),
    ("Felodipine", "Plendil", "AstraZeneca", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),
    ("Lercanidipine", "Zanidip", "Recordati", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"),
    ]),

    # ── Antihypertensives – ACE inhibitors ───────────────────────────────────
    ("Enalapril", "Vasotec", "MSD", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("1.25mg/ml", IN, "mg"),
    ]),
    ("Lisinopril", "Zestril", "AstraZeneca", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("40mg", T, "mg"),
    ]),
    ("Ramipril", "Altace", "Sanofi", False, [
        ("1.25mg", C, "mg"), ("2.5mg", C, "mg"), ("5mg", C, "mg"), ("10mg", C, "mg"),
    ]),
    ("Perindopril", "Aceon", "Servier", False, [
        ("2mg", T, "mg"), ("4mg", T, "mg"), ("8mg", T, "mg"),
    ]),
    ("Captopril", "Capoten", "BMS", False, [
        ("12.5mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
    ]),

    # ── Antihypertensives – ARBs ──────────────────────────────────────────────
    ("Telmisartan", "Micardis", "Boehringer", False, [
        ("20mg", T, "mg"), ("40mg", T, "mg"), ("80mg", T, "mg"),
    ]),
    ("Losartan", "Cozaar", "MSD", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
    ]),
    ("Olmesartan", "Benicar", "Daiichi Sankyo", False, [
        ("5mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
    ]),
    ("Valsartan", "Diovan", "Novartis", False, [
        ("40mg", C, "mg"), ("80mg", C, "mg"), ("160mg", C, "mg"), ("320mg", C, "mg"),
    ]),
    ("Candesartan", "Atacand", "AstraZeneca", False, [
        ("4mg", T, "mg"), ("8mg", T, "mg"), ("16mg", T, "mg"), ("32mg", T, "mg"),
    ]),
    ("Irbesartan", "Avapro", "Sanofi", False, [
        ("75mg", T, "mg"), ("150mg", T, "mg"), ("300mg", T, "mg"),
    ]),

    # ── Antihypertensives – Beta-blockers ─────────────────────────────────────
    ("Metoprolol", "Betaloc", "AstraZeneca", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
        ("200mg SR", T, "mg"), ("1mg/ml", IN, "mg"),
    ]),
    ("Atenolol", "Tenormin", "AstraZeneca", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
        ("0.5mg/ml", IN, "mg"),
    ]),
    ("Carvedilol", "Coreg", "GSK", False, [
        ("3.125mg", T, "mg"), ("6.25mg", T, "mg"), ("12.5mg", T, "mg"), ("25mg", T, "mg"),
    ]),
    ("Bisoprolol", "Zebeta", "Duramed", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),
    ("Propranolol", "Inderal", "AstraZeneca", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"), ("80mg", T, "mg"),
        ("160mg LA", C, "mg"), ("1mg/ml", IN, "mg"),
    ]),
    ("Nebivolol", "Bystolic", "Forest Labs", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),

    # ── Diuretics ─────────────────────────────────────────────────────────────
    ("Furosemide", "Lasix", "Sanofi", False, [
        ("20mg", T, "mg"), ("40mg", T, "mg"), ("80mg", T, "mg"),
        ("10mg/ml", IN, "mg"),
    ]),
    ("Hydrochlorothiazide", "Hydrazide", "Novartis", False, [
        ("12.5mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
    ]),
    ("Chlorthalidone", "Hygroton", "Novartis", False, [
        ("12.5mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
    ]),
    ("Indapamide", "Lozol", "Servier", False, [
        ("1.25mg", T, "mg"), ("2.5mg", T, "mg"),
    ]),
    ("Spironolactone", "Aldactone", "Pfizer", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
    ]),
    ("Eplerenone", "Inspra", "Pfizer", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"),
    ]),
    ("Torsemide", "Demadex", "Roche", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"), ("100mg", T, "mg"),
        ("10mg/ml", IN, "mg"),
    ]),
    ("Mannitol", "Osmitrol", "Baxter", False, [
        ("20%", IN, "%"),
    ]),

    # ── Alpha-blockers / Centrally acting ─────────────────────────────────────
    ("Prazosin", "Minipress", "Pfizer", False, [
        ("1mg", C, "mg"), ("2mg", C, "mg"), ("5mg", C, "mg"),
    ]),
    ("Doxazosin", "Cardura", "Pfizer", False, [
        ("1mg", T, "mg"), ("2mg", T, "mg"), ("4mg", T, "mg"), ("8mg", T, "mg"),
    ]),
    ("Clonidine", "Catapres", "Boehringer", False, [
        ("0.1mg", T, "mg"), ("0.2mg", T, "mg"), ("0.3mg", T, "mg"),
        ("0.15mg/ml", IN, "mg"),
    ]),
    ("Methyldopa", "Aldomet", "MSD", False, [
        ("125mg", T, "mg"), ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("250mg/5ml", IN, "mg"),
    ]),
    ("Hydralazine", "Apresoline", "Novartis", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
        ("20mg/ml", IN, "mg"),
    ]),

    # ── Antidiabetics – Oral ──────────────────────────────────────────────────
    ("Metformin", "Glucophage", "Merck", False, [
        ("500mg", T, "mg"), ("850mg", T, "mg"), ("1000mg", T, "mg"),
        ("500mg SR", T, "mg"), ("1000mg SR", T, "mg"),
        ("500mg/5ml", L, "mg"),
    ]),
    ("Glibenclamide", "Daonil", "Sanofi", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"),
    ]),
    ("Glipizide", "Glucotrol", "Pfizer", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
        ("5mg XL", T, "mg"), ("10mg XL", T, "mg"),
    ]),
    ("Gliclazide", "Diamicron", "Servier", False, [
        ("40mg", T, "mg"), ("80mg", T, "mg"), ("30mg MR", T, "mg"), ("60mg MR", T, "mg"),
    ]),
    ("Glimepiride", "Amaryl", "Sanofi", False, [
        ("1mg", T, "mg"), ("2mg", T, "mg"), ("3mg", T, "mg"), ("4mg", T, "mg"),
    ]),
    ("Sitagliptin", "Januvia", "MSD", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
    ]),
    ("Vildagliptin", "Galvus", "Novartis", False, [
        ("50mg", T, "mg"),
    ]),
    ("Pioglitazone", "Actos", "Takeda", False, [
        ("15mg", T, "mg"), ("30mg", T, "mg"), ("45mg", T, "mg"),
    ]),
    ("Dapagliflozin", "Farxiga", "AstraZeneca", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),
    ("Empagliflozin", "Jardiance", "Boehringer", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"),
    ]),
    ("Canagliflozin", "Invokana", "Janssen", False, [
        ("100mg", T, "mg"), ("300mg", T, "mg"),
    ]),
    ("Repaglinide", "Prandin", "Novo Nordisk", False, [
        ("0.5mg", T, "mg"), ("1mg", T, "mg"), ("2mg", T, "mg"),
    ]),
    ("Acarbose", "Glucobay", "Bayer", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
    ]),

    # ── Antidiabetics – Insulin ───────────────────────────────────────────────
    ("Insulin Regular", "Actrapid", "Novo Nordisk", False, [
        ("100IU/ml", IN, "IU"),
    ]),
    ("Insulin NPH", "Insulatard", "Novo Nordisk", False, [
        ("100IU/ml", IN, "IU"),
    ]),
    ("Insulin Glargine", "Lantus", "Sanofi", False, [
        ("100IU/ml", IN, "IU"), ("300IU/ml", IN, "IU"),
    ]),
    ("Insulin Aspart", "NovoRapid", "Novo Nordisk", False, [
        ("100IU/ml", IN, "IU"),
    ]),
    ("Insulin Lispro", "Humalog", "Lilly", False, [
        ("100IU/ml", IN, "IU"), ("200IU/ml", IN, "IU"),
    ]),
    ("Insulin Detemir", "Levemir", "Novo Nordisk", False, [
        ("100IU/ml", IN, "IU"),
    ]),
    ("Insulin 30/70", "Mixtard 30", "Novo Nordisk", False, [
        ("100IU/ml", IN, "IU"),
    ]),

    # ── Lipid-lowering ────────────────────────────────────────────────────────
    ("Atorvastatin", "Lipitor", "Pfizer", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("40mg", T, "mg"), ("80mg", T, "mg"),
    ]),
    ("Rosuvastatin", "Crestor", "AstraZeneca", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
    ]),
    ("Simvastatin", "Zocor", "MSD", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"), ("80mg", T, "mg"),
    ]),
    ("Pravastatin", "Pravachol", "BMS", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"), ("80mg", T, "mg"),
    ]),
    ("Lovastatin", "Mevacor", "MSD", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
    ]),
    ("Fenofibrate", "Tricor", "Abbott", False, [
        ("67mg", C, "mg"), ("134mg", C, "mg"), ("145mg", T, "mg"), ("200mg", C, "mg"),
    ]),
    ("Gemfibrozil", "Lopid", "Pfizer", False, [
        ("300mg", C, "mg"), ("600mg", T, "mg"),
    ]),
    ("Ezetimibe", "Zetia", "MSD", False, [
        ("10mg", T, "mg"),
    ]),

    # ── Anticoagulants ────────────────────────────────────────────────────────
    ("Warfarin", "Coumadin", "BMS", False, [
        ("1mg", T, "mg"), ("2mg", T, "mg"), ("5mg", T, "mg"),
    ]),
    ("Heparin", "Heparin", "Pfizer", False, [
        ("1000IU/ml", IN, "IU"), ("5000IU/ml", IN, "IU"), ("25000IU/ml", IN, "IU"),
    ]),
    ("Enoxaparin", "Clexane", "Sanofi", False, [
        ("20mg/0.2ml", IN, "mg"), ("40mg/0.4ml", IN, "mg"),
        ("60mg/0.6ml", IN, "mg"), ("80mg/0.8ml", IN, "mg"), ("100mg/1ml", IN, "mg"),
    ]),
    ("Rivaroxaban", "Xarelto", "Bayer", False, [
        ("10mg", T, "mg"), ("15mg", T, "mg"), ("20mg", T, "mg"),
    ]),
    ("Dabigatran", "Pradaxa", "Boehringer", False, [
        ("75mg", C, "mg"), ("110mg", C, "mg"), ("150mg", C, "mg"),
    ]),
    ("Apixaban", "Eliquis", "BMS/Pfizer", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"),
    ]),
    ("Clopidogrel", "Plavix", "Sanofi/BMS", False, [
        ("75mg", T, "mg"), ("300mg", T, "mg"),
    ]),
    ("Ticagrelor", "Brilinta", "AstraZeneca", False, [
        ("60mg", T, "mg"), ("90mg", T, "mg"),
    ]),

    # ── GI – Proton pump inhibitors ───────────────────────────────────────────
    ("Omeprazole", "Prilosec", "AstraZeneca", False, [
        ("10mg", C, "mg"), ("20mg", C, "mg"), ("40mg", C, "mg"),
        ("20mg/vial", IN, "mg"), ("40mg/vial", IN, "mg"),
    ]),
    ("Pantoprazole", "Protonix", "Wyeth", False, [
        ("20mg", T, "mg"), ("40mg", T, "mg"), ("40mg/vial", IN, "mg"),
    ]),
    ("Rabeprazole", "Aciphex", "Eisai", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"),
    ]),
    ("Lansoprazole", "Prevacid", "Takeda", False, [
        ("15mg", C, "mg"), ("30mg", C, "mg"),
        ("30mg/vial", IN, "mg"),
    ]),
    ("Esomeprazole", "Nexium", "AstraZeneca", False, [
        ("20mg", C, "mg"), ("40mg", C, "mg"), ("40mg/vial", IN, "mg"),
    ]),
    ("Dexlansoprazole", "Dexilant", "Takeda", False, [
        ("30mg", C, "mg"), ("60mg", C, "mg"),
    ]),

    # ── GI – H2 blockers ──────────────────────────────────────────────────────
    ("Ranitidine", "Zantac", "GSK", False, [
        ("75mg", T, "mg"), ("150mg", T, "mg"), ("300mg", T, "mg"),
        ("75mg/5ml", L, "mg"), ("25mg/ml", IN, "mg"),
    ]),
    ("Famotidine", "Pepcid", "MSD", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
        ("10mg/ml", IN, "mg"),
    ]),

    # ── GI – Motility / Antiemetics ───────────────────────────────────────────
    ("Metoclopramide", "Reglan", "Wyeth", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"),
        ("5mg/5ml", L, "mg"), ("5mg/ml", IN, "mg"),
    ]),
    ("Domperidone", "Motilium", "Janssen", False, [
        ("10mg", T, "mg"), ("30mg suppository", T, "mg"),
        ("1mg/ml", L, "mg"),
    ]),
    ("Ondansetron", "Zofran", "GSK", False, [
        ("4mg", T, "mg"), ("8mg", T, "mg"),
        ("4mg/5ml", L, "mg"), ("2mg/ml", IN, "mg"),
    ]),
    ("Granisetron", "Kytril", "Roche", False, [
        ("1mg", T, "mg"), ("2mg", T, "mg"),
        ("1mg/ml", IN, "mg"),
    ]),
    ("Promethazine", "Phenergan", "Wyeth", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
        ("5mg/5ml", L, "mg"), ("25mg/ml", IN, "mg"),
    ]),

    # ── GI – Laxatives / Antidiarrhoeals ──────────────────────────────────────
    ("Loperamide", "Imodium", "Janssen", False, [
        ("2mg", C, "mg"), ("1mg/5ml", L, "mg"),
    ]),
    ("Bisacodyl", "Dulcolax", "Boehringer", False, [
        ("5mg", T, "mg"), ("10mg suppository", TP, "mg"),
    ]),
    ("Senna", "Senokot", "Reckitt", False, [
        ("7.5mg", T, "mg"), ("15mg", T, "mg"), ("7.5mg/5ml", L, "mg"),
    ]),
    ("Lactulose", "Duphalac", "Solvay", False, [
        ("10g/15ml", L, "g"),
    ]),
    ("Psyllium Husk", "Isabgol", "Procter & Gamble", False, [
        ("3.4g/dose", L, "g"),
    ]),
    ("Sucralfate", "Carafate", "Aventis", False, [
        ("500mg", T, "mg"), ("1000mg", T, "mg"), ("1000mg/10ml", L, "mg"),
    ]),
    ("Misoprostol", "Cytotec", "Pfizer", False, [
        ("200mcg", T, "mcg"),
    ]),
    ("Mesalamine", "Asacol", "Procter & Gamble", False, [
        ("400mg", T, "mg"), ("800mg", T, "mg"), ("1200mg", T, "mg"),
        ("4g/60ml enema", TP, "g"),
    ]),
    ("Oral Rehydration Salts", "Electral", "FDC", False, [
        ("21.8g/1L", L, "g"),
    ]),
    ("Activated Charcoal", "Carbomix", "Actavis", False, [
        ("50g/250ml", L, "g"),
    ]),

    # ── Respiratory – Bronchodilators ─────────────────────────────────────────
    ("Salbutamol", "Ventolin", "GSK", False, [
        ("2mg", T, "mg"), ("4mg", T, "mg"),
        ("2mg/5ml", L, "mg"),
        ("100mcg/dose inhaler", TP, "mcg"),
        ("5mg/ml nebulizer", L, "mg"),
        ("500mcg/ml", IN, "mcg"),
    ]),
    ("Terbutaline", "Bricanyl", "AstraZeneca", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"),
        ("1.5mg/5ml", L, "mg"),
        ("250mcg/dose inhaler", TP, "mcg"),
        ("0.5mg/ml", IN, "mg"),
    ]),
    ("Salmeterol", "Serevent", "GSK", False, [
        ("25mcg/dose inhaler", TP, "mcg"), ("50mcg/dose inhaler", TP, "mcg"),
    ]),
    ("Formoterol", "Foradil", "Novartis", False, [
        ("12mcg/dose inhaler", TP, "mcg"),
    ]),
    ("Ipratropium Bromide", "Atrovent", "Boehringer", False, [
        ("20mcg/dose inhaler", TP, "mcg"),
        ("250mcg/ml nebulizer", L, "mcg"), ("500mcg/ml nebulizer", L, "mcg"),
    ]),
    ("Tiotropium", "Spiriva", "Boehringer", False, [
        ("18mcg/dose inhaler", TP, "mcg"), ("2.5mcg/dose Respimat", TP, "mcg"),
    ]),
    ("Montelukast", "Singulair", "MSD", False, [
        ("4mg chewable", T, "mg"), ("5mg chewable", T, "mg"), ("10mg", T, "mg"),
        ("4mg granules", T, "mg"),
    ]),
    ("Theophylline", "Theo-Dur", "Key Pharma", False, [
        ("100mg", T, "mg"), ("200mg", T, "mg"), ("300mg SR", T, "mg"),
        ("400mg SR", T, "mg"),
    ]),
    ("Aminophylline", "Phyllocontin", "Napp", False, [
        ("100mg", T, "mg"), ("225mg SR", T, "mg"),
        ("25mg/ml", IN, "mg"),
    ]),

    # ── Respiratory – Inhaled corticosteroids ─────────────────────────────────
    ("Beclomethasone", "Qvar", "Teva", False, [
        ("50mcg/dose", TP, "mcg"), ("100mcg/dose", TP, "mcg"), ("250mcg/dose", TP, "mcg"),
    ]),
    ("Budesonide", "Pulmicort", "AstraZeneca", False, [
        ("100mcg/dose", TP, "mcg"), ("200mcg/dose", TP, "mcg"), ("400mcg/dose", TP, "mcg"),
        ("0.5mg/2ml nebulizer", L, "mg"), ("1mg/2ml nebulizer", L, "mg"),
    ]),
    ("Fluticasone", "Flixotide", "GSK", False, [
        ("50mcg/dose", TP, "mcg"), ("125mcg/dose", TP, "mcg"), ("250mcg/dose", TP, "mcg"),
        ("500mcg/dose", TP, "mcg"),
    ]),
    ("Mometasone", "Asmanex", "MSD", False, [
        ("110mcg/dose", TP, "mcg"), ("220mcg/dose", TP, "mcg"),
    ]),

    # ── Respiratory – Cough / Mucolytics ──────────────────────────────────────
    ("Dextromethorphan", "Robitussin", "Pfizer", False, [
        ("10mg/5ml", L, "mg"), ("15mg/5ml", L, "mg"),
    ]),
    ("Bromhexine", "Bisolvon", "Boehringer", False, [
        ("4mg", T, "mg"), ("8mg", T, "mg"),
        ("2mg/5ml", L, "mg"), ("4mg/5ml", L, "mg"),
        ("4mg/2ml", IN, "mg"),
    ]),
    ("Ambroxol", "Mucosolvan", "Boehringer", False, [
        ("30mg", T, "mg"), ("75mg SR", C, "mg"),
        ("15mg/5ml", L, "mg"), ("30mg/5ml", L, "mg"),
        ("15mg/2ml", IN, "mg"),
    ]),
    ("Acetylcysteine", "Fluimucil", "Zambon", False, [
        ("200mg", C, "mg"), ("600mg effervescent", T, "mg"),
        ("100mg/ml", IN, "mg"),
    ]),
    ("Guaifenesin", "Robitussin", "Pfizer", False, [
        ("100mg/5ml", L, "mg"), ("200mg", T, "mg"), ("400mg", T, "mg"),
    ]),

    # ── Antihistamines ────────────────────────────────────────────────────────
    ("Cetirizine", "Zyrtec", "UCB", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("5mg/5ml", L, "mg"),
    ]),
    ("Loratadine", "Claritin", "Schering-Plough", False, [
        ("10mg", T, "mg"), ("5mg/5ml", L, "mg"),
    ]),
    ("Fexofenadine", "Allegra", "Sanofi", False, [
        ("30mg", T, "mg"), ("60mg", T, "mg"), ("120mg", T, "mg"), ("180mg", T, "mg"),
        ("30mg/5ml", L, "mg"),
    ]),
    ("Levocetirizine", "Xyzal", "UCB", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("2.5mg/5ml", L, "mg"),
    ]),
    ("Desloratadine", "Clarinex", "Schering-Plough", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("2.5mg/5ml", L, "mg"),
    ]),
    ("Bilastine", "Bilaxten", "Faes Farma", False, [
        ("20mg", T, "mg"),
    ]),
    ("Chlorphenamine", "Piriton", "GSK", False, [
        ("4mg", T, "mg"), ("2mg/5ml", L, "mg"), ("10mg/ml", IN, "mg"),
    ]),
    ("Hydroxyzine", "Atarax", "UCB", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
        ("10mg/5ml", L, "mg"), ("25mg/ml", IN, "mg"),
    ]),
    ("Diphenhydramine", "Benadryl", "Pfizer", False, [
        ("25mg", C, "mg"), ("50mg", C, "mg"),
        ("12.5mg/5ml", L, "mg"), ("10mg/ml", IN, "mg"),
    ]),

    # ── Corticosteroids ───────────────────────────────────────────────────────
    ("Prednisolone", "Omnacortil", "Macleods", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
        ("5mg/5ml", L, "mg"), ("15mg/5ml", L, "mg"),
    ]),
    ("Dexamethasone", "Decadron", "MSD", False, [
        ("0.5mg", T, "mg"), ("0.75mg", T, "mg"), ("4mg", T, "mg"),
        ("0.5mg/5ml", L, "mg"),
        ("4mg/ml", IN, "mg"), ("8mg/2ml", IN, "mg"),
        ("0.1%", TP, "%"),
    ]),
    ("Hydrocortisone", "Cortef", "Pfizer", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("100mg/vial", IN, "mg"), ("500mg/vial", IN, "mg"),
        ("1%", TP, "%"), ("2.5%", TP, "%"),
    ]),
    ("Betamethasone", "Betnesol", "GSK", False, [
        ("0.5mg", T, "mg"), ("1mg", T, "mg"),
        ("4mg/ml", IN, "mg"),
        ("0.05%", TP, "%"), ("0.1%", TP, "%"), ("0.12%", TP, "%"),
    ]),
    ("Triamcinolone", "Kenacort", "BMS", False, [
        ("4mg", T, "mg"), ("8mg", T, "mg"),
        ("10mg/ml", IN, "mg"), ("40mg/ml", IN, "mg"),
        ("0.1%", TP, "%"),
    ]),
    ("Methylprednisolone", "Medrol", "Pfizer", False, [
        ("4mg", T, "mg"), ("8mg", T, "mg"), ("16mg", T, "mg"), ("32mg", T, "mg"),
        ("40mg/vial", IN, "mg"), ("125mg/vial", IN, "mg"), ("500mg/vial", IN, "mg"),
        ("1000mg/vial", IN, "mg"),
    ]),
    ("Fludrocortisone", "Florinef", "Squibb", False, [
        ("0.1mg", T, "mg"),
    ]),

    # ── Mental Health – Antidepressants ───────────────────────────────────────
    ("Amitriptyline", "Tryptomer", "Merck", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"), ("75mg", T, "mg"),
        ("100mg", T, "mg"),
    ]),
    ("Nortriptyline", "Sensival", "Eli Lilly", False, [
        ("10mg", C, "mg"), ("25mg", C, "mg"), ("50mg", C, "mg"), ("75mg", C, "mg"),
        ("10mg/5ml", L, "mg"),
    ]),
    ("Imipramine", "Tofranil", "Novartis", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
    ]),
    ("Fluoxetine", "Prozac", "Lilly", False, [
        ("10mg", C, "mg"), ("20mg", C, "mg"), ("40mg", C, "mg"), ("60mg", C, "mg"),
        ("20mg/5ml", L, "mg"),
    ]),
    ("Sertraline", "Zoloft", "Pfizer", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
        ("20mg/ml", L, "mg"),
    ]),
    ("Paroxetine", "Paxil", "GSK", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("30mg", T, "mg"), ("40mg", T, "mg"),
        ("10mg/5ml", L, "mg"),
    ]),
    ("Escitalopram", "Lexapro", "Lundbeck", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("5mg/5ml", L, "mg"),
    ]),
    ("Citalopram", "Celexa", "Lundbeck", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
        ("2mg/ml", L, "mg"),
    ]),
    ("Venlafaxine", "Effexor", "Wyeth", False, [
        ("25mg", T, "mg"), ("37.5mg", T, "mg"), ("50mg", T, "mg"), ("75mg", T, "mg"),
        ("37.5mg XR", C, "mg"), ("75mg XR", C, "mg"), ("150mg XR", C, "mg"),
    ]),
    ("Duloxetine", "Cymbalta", "Lilly", False, [
        ("20mg", C, "mg"), ("30mg", C, "mg"), ("60mg", C, "mg"),
    ]),
    ("Mirtazapine", "Remeron", "Organon", False, [
        ("7.5mg", T, "mg"), ("15mg", T, "mg"), ("30mg", T, "mg"), ("45mg", T, "mg"),
    ]),
    ("Bupropion", "Wellbutrin", "GSK", False, [
        ("75mg", T, "mg"), ("100mg", T, "mg"),
        ("100mg SR", T, "mg"), ("150mg SR", T, "mg"), ("200mg SR", T, "mg"),
        ("150mg XL", T, "mg"), ("300mg XL", T, "mg"),
    ]),

    # ── Mental Health – Antipsychotics ────────────────────────────────────────
    ("Haloperidol", "Haldol", "Janssen", False, [
        ("0.5mg", T, "mg"), ("1mg", T, "mg"), ("2mg", T, "mg"), ("5mg", T, "mg"),
        ("10mg", T, "mg"), ("2mg/ml", L, "mg"), ("5mg/ml", IN, "mg"),
    ]),
    ("Chlorpromazine", "Largactil", "Sanofi", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
        ("25mg/5ml", L, "mg"), ("25mg/ml", IN, "mg"),
    ]),
    ("Risperidone", "Risperdal", "Janssen", False, [
        ("0.25mg", T, "mg"), ("0.5mg", T, "mg"), ("1mg", T, "mg"), ("2mg", T, "mg"),
        ("3mg", T, "mg"), ("4mg", T, "mg"), ("1mg/ml", L, "mg"),
    ]),
    ("Olanzapine", "Zyprexa", "Lilly", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("7.5mg", T, "mg"), ("10mg", T, "mg"),
        ("15mg", T, "mg"), ("20mg", T, "mg"), ("10mg/vial", IN, "mg"),
    ]),
    ("Quetiapine", "Seroquel", "AstraZeneca", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"), ("200mg", T, "mg"),
        ("300mg", T, "mg"), ("400mg", T, "mg"),
        ("50mg XR", T, "mg"), ("150mg XR", T, "mg"), ("300mg XR", T, "mg"),
    ]),
    ("Clozapine", "Clozaril", "Novartis", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"), ("200mg", T, "mg"),
        ("50mg/ml", L, "mg"),
    ]),
    ("Aripiprazole", "Abilify", "Otsuka", False, [
        ("2mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"), ("15mg", T, "mg"),
        ("20mg", T, "mg"), ("30mg", T, "mg"), ("1mg/ml", L, "mg"),
        ("7.5mg/ml", IN, "mg"),
    ]),
    ("Lithium Carbonate", "Eskalith", "GSK", False, [
        ("150mg", C, "mg"), ("300mg", C, "mg"), ("600mg", C, "mg"),
        ("450mg CR", T, "mg"),
    ]),

    # ── Mental Health – Anxiolytics / Sedatives ───────────────────────────────
    ("Diazepam", "Valium", "Roche", True, [
        ("2mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
        ("2mg/5ml", L, "mg"), ("5mg/ml", IN, "mg"),
    ]),
    ("Lorazepam", "Ativan", "Wyeth", True, [
        ("0.5mg", T, "mg"), ("1mg", T, "mg"), ("2mg", T, "mg"),
        ("2mg/ml", IN, "mg"), ("4mg/ml", IN, "mg"),
    ]),
    ("Alprazolam", "Xanax", "Pfizer", True, [
        ("0.25mg", T, "mg"), ("0.5mg", T, "mg"), ("1mg", T, "mg"), ("2mg", T, "mg"),
    ]),
    ("Clonazepam", "Klonopin", "Roche", True, [
        ("0.25mg", T, "mg"), ("0.5mg", T, "mg"), ("1mg", T, "mg"), ("2mg", T, "mg"),
        ("2.5mg/ml", L, "mg"), ("1mg/ml", IN, "mg"),
    ]),
    ("Zolpidem", "Ambien", "Sanofi", True, [
        ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),
    ("Buspirone", "Buspar", "BMS", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("15mg", T, "mg"), ("30mg", T, "mg"),
    ]),

    # ── Antiepileptics ────────────────────────────────────────────────────────
    ("Phenytoin", "Dilantin", "Pfizer", False, [
        ("30mg", C, "mg"), ("100mg", C, "mg"),
        ("30mg/5ml", L, "mg"), ("125mg/5ml", L, "mg"),
        ("50mg/ml", IN, "mg"),
    ]),
    ("Carbamazepine", "Tegretol", "Novartis", False, [
        ("100mg", T, "mg"), ("200mg", T, "mg"), ("400mg", T, "mg"),
        ("100mg/5ml", L, "mg"),
        ("200mg CR", T, "mg"), ("400mg CR", T, "mg"),
    ]),
    ("Valproate", "Depakene", "Abbott", False, [
        ("200mg", T, "mg"), ("500mg", T, "mg"),
        ("200mg/5ml", L, "mg"),
        ("400mg/4ml", IN, "mg"),
        ("200mg EC", T, "mg"), ("500mg EC", T, "mg"),
    ]),
    ("Levetiracetam", "Keppra", "UCB", False, [
        ("250mg", T, "mg"), ("500mg", T, "mg"), ("750mg", T, "mg"), ("1000mg", T, "mg"),
        ("100mg/ml", L, "mg"), ("500mg/5ml", IN, "mg"),
    ]),
    ("Lamotrigine", "Lamictal", "GSK", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"), ("200mg", T, "mg"),
        ("2mg/ml", L, "mg"),
    ]),
    ("Oxcarbazepine", "Trileptal", "Novartis", False, [
        ("150mg", T, "mg"), ("300mg", T, "mg"), ("600mg", T, "mg"),
        ("60mg/ml", L, "mg"),
    ]),
    ("Gabapentin", "Neurontin", "Pfizer", False, [
        ("100mg", C, "mg"), ("300mg", C, "mg"), ("400mg", C, "mg"),
        ("600mg", T, "mg"), ("800mg", T, "mg"),
        ("250mg/5ml", L, "mg"),
    ]),
    ("Pregabalin", "Lyrica", "Pfizer", False, [
        ("25mg", C, "mg"), ("50mg", C, "mg"), ("75mg", C, "mg"), ("100mg", C, "mg"),
        ("150mg", C, "mg"), ("200mg", C, "mg"), ("225mg", C, "mg"), ("300mg", C, "mg"),
    ]),
    ("Topiramate", "Topamax", "Janssen", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"), ("200mg", T, "mg"),
        ("15mg sprinkle", C, "mg"), ("25mg sprinkle", C, "mg"),
    ]),
    ("Phenobarbitone", "Luminal", "Winthrop", True, [
        ("15mg", T, "mg"), ("30mg", T, "mg"), ("60mg", T, "mg"), ("100mg", T, "mg"),
        ("15mg/5ml", L, "mg"), ("200mg/ml", IN, "mg"),
    ]),

    # ── Thyroid ───────────────────────────────────────────────────────────────
    ("Levothyroxine", "Eltroxin", "GSK", False, [
        ("25mcg", T, "mcg"), ("50mcg", T, "mcg"), ("75mcg", T, "mcg"),
        ("88mcg", T, "mcg"), ("100mcg", T, "mcg"), ("112mcg", T, "mcg"),
        ("125mcg", T, "mcg"), ("150mcg", T, "mcg"), ("175mcg", T, "mcg"),
        ("200mcg", T, "mcg"), ("500mcg/vial", IN, "mcg"),
    ]),
    ("Carbimazole", "Neo-Mercazole", "Roche", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
    ]),
    ("Propylthiouracil", "PTU", "Guilini", False, [
        ("50mg", T, "mg"),
    ]),

    # ── Vitamins / Minerals ───────────────────────────────────────────────────
    ("Ferrous Sulfate", "Fer-In-Sol", "Mead Johnson", False, [
        ("200mg", T, "mg"), ("300mg", T, "mg"),
        ("25mg/ml", L, "mg"),
    ]),
    ("Ferrous Fumarate", "Fersaday", "MSD", False, [
        ("210mg", T, "mg"), ("305mg", T, "mg"),
        ("140mg/5ml", L, "mg"),
    ]),
    ("Iron Sucrose", "Venofer", "Vifor", False, [
        ("20mg/ml", IN, "mg"),
    ]),
    ("Folic Acid", "Folvite", "Lederle", False, [
        ("0.4mg", T, "mg"), ("1mg", T, "mg"), ("5mg", T, "mg"),
        ("15mg/ml", IN, "mg"),
    ]),
    ("Cyanocobalamin", "Neurobion", "Merck", False, [
        ("50mcg", T, "mcg"), ("500mcg", T, "mcg"), ("1000mcg", T, "mcg"),
        ("1000mcg/ml", IN, "mcg"),
    ]),
    ("Pyridoxine", "Becosule", "Pfizer", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("40mg", T, "mg"),
        ("100mg/ml", IN, "mg"),
    ]),
    ("Thiamine", "Benerva", "Roche", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg", T, "mg"),
        ("100mg/ml", IN, "mg"),
    ]),
    ("Ascorbic Acid", "Celin", "GSK", False, [
        ("100mg", T, "mg"), ("250mg", T, "mg"), ("500mg", T, "mg"),
        ("100mg/5ml", L, "mg"),
    ]),
    ("Cholecalciferol", "D-Rise", "USV", False, [
        ("400IU", T, "IU"), ("1000IU", T, "IU"), ("2000IU", T, "IU"),
        ("5000IU", C, "IU"), ("60000IU", C, "IU"),
        ("400IU/ml", L, "IU"), ("600000IU/ml", IN, "IU"),
    ]),
    ("Calcium Carbonate", "Shelcal", "Elder", False, [
        ("500mg", T, "mg"), ("1000mg", T, "mg"),
        ("500mg/5ml", L, "mg"),
    ]),
    ("Calcium Gluconate", "Calcicol", "Macleods", False, [
        ("500mg", T, "mg"), ("1000mg", T, "mg"), ("100mg/ml", IN, "mg"),
    ]),
    ("Zinc Sulfate", "Zevit", "German Remedies", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("40mg", T, "mg"),
        ("10mg/5ml", L, "mg"),
    ]),
    ("Potassium Chloride", "Slow-K", "Novartis", False, [
        ("600mg", T, "mg"), ("20mEq/10ml", IN, "mEq"), ("40mEq/20ml", IN, "mEq"),
    ]),
    ("Magnesium Sulfate", "Magsulf", "Pfizer", False, [
        ("500mg/ml", IN, "mg"),
    ]),
    ("Retinol", "AKVit-A", "Cadila", False, [
        ("50000IU", C, "IU"), ("100000IU/ml", IN, "IU"),
    ]),
    ("Alpha Tocopherol", "Evion", "Merck", False, [
        ("100mg", C, "mg"), ("200mg", C, "mg"), ("400mg", C, "mg"),
    ]),

    # ── Immunosuppressants / DMARDs ───────────────────────────────────────────
    ("Methotrexate", "Methofar", "Cipla", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
        ("25mg/ml", IN, "mg"), ("50mg/2ml", IN, "mg"),
    ]),
    ("Hydroxychloroquine", "Plaquenil", "Sanofi", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"),
    ]),
    ("Leflunomide", "Arava", "Sanofi", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("100mg", T, "mg"),
    ]),
    ("Azathioprine", "Imuran", "Aspen", False, [
        ("25mg", T, "mg"), ("50mg", T, "mg"), ("100mg/vial", IN, "mg"),
    ]),
    ("Cyclosporine", "Sandimmun", "Novartis", False, [
        ("10mg", C, "mg"), ("25mg", C, "mg"), ("50mg", C, "mg"), ("100mg", C, "mg"),
        ("50mg/ml oral", L, "mg"), ("50mg/ml", IN, "mg"),
    ]),
    ("Tacrolimus", "Prograf", "Astellas", False, [
        ("0.5mg", C, "mg"), ("1mg", C, "mg"), ("5mg", C, "mg"),
        ("5mg/ml", IN, "mg"),
    ]),
    ("Mycophenolate Mofetil", "CellCept", "Roche", False, [
        ("250mg", C, "mg"), ("500mg", T, "mg"), ("500mg/vial", IN, "mg"),
    ]),
    ("Colchicine", "Colcrys", "Takeda", False, [
        ("0.5mg", T, "mg"), ("0.6mg", T, "mg"),
    ]),
    ("Allopurinol", "Zyloric", "GSK", False, [
        ("100mg", T, "mg"), ("300mg", T, "mg"),
    ]),

    # ── Antiparasitics ────────────────────────────────────────────────────────
    ("Albendazole", "Zentel", "GSK", False, [
        ("200mg", T, "mg"), ("400mg", T, "mg"), ("100mg/5ml", L, "mg"),
    ]),
    ("Mebendazole", "Vermox", "Janssen", False, [
        ("100mg", T, "mg"), ("500mg", T, "mg"), ("100mg/5ml", L, "mg"),
    ]),
    ("Ivermectin", "Mectizan", "MSD", False, [
        ("3mg", T, "mg"), ("6mg", T, "mg"), ("12mg", T, "mg"),
    ]),
    ("Praziquantel", "Biltricide", "Bayer", False, [
        ("150mg", T, "mg"), ("600mg", T, "mg"),
    ]),
    ("Chloroquine", "Aralen", "Sanofi", False, [
        ("150mg", T, "mg"), ("250mg", T, "mg"),
        ("40mg/ml", IN, "mg"),
    ]),
    ("Artemether + Lumefantrine", "Coartem", "Novartis", False, [
        ("20mg/120mg", T, "mg"),
    ]),
    ("Artesunate", "Falcimon", "Ipca", False, [
        ("50mg", T, "mg"), ("100mg", T, "mg"), ("60mg/vial", IN, "mg"),
    ]),
    ("Primaquine", "Primaquine", "Sanofi", False, [
        ("2.5mg", T, "mg"), ("7.5mg", T, "mg"), ("15mg", T, "mg"),
    ]),
    ("Diethylcarbamazine", "Hetrazan", "Lederle", False, [
        ("50mg", T, "mg"), ("100mg", T, "mg"),
    ]),

    # ── Ophthalmic Topicals ───────────────────────────────────────────────────
    ("Timolol Eye Drops", "Timoptic", "MSD", False, [
        ("0.25%", TP, "%"), ("0.5%", TP, "%"),
    ]),
    ("Brimonidine Eye Drops", "Alphagan", "Allergan", False, [
        ("0.1%", TP, "%"), ("0.15%", TP, "%"), ("0.2%", TP, "%"),
    ]),
    ("Latanoprost Eye Drops", "Xalatan", "Pfizer", False, [
        ("0.005%", TP, "%"),
    ]),
    ("Ciprofloxacin Eye Drops", "Ciloxan", "Alcon", False, [
        ("0.3%", TP, "%"),
    ]),
    ("Tobramycin Eye Drops", "Tobrex", "Alcon", False, [
        ("0.3%", TP, "%"),
    ]),
    ("Prednisolone Eye Drops", "Pred Forte", "Allergan", False, [
        ("0.12%", TP, "%"), ("1%", TP, "%"),
    ]),
    ("Dexamethasone Eye Drops", "Maxidex", "Alcon", False, [
        ("0.1%", TP, "%"),
    ]),
    ("Pilocarpine Eye Drops", "Isopto Carpine", "Alcon", False, [
        ("0.5%", TP, "%"), ("1%", TP, "%"), ("2%", TP, "%"), ("4%", TP, "%"),
    ]),
    ("Artificial Tears", "Refresh", "Allergan", False, [
        ("0.5%", TP, "%"),
    ]),
    ("Moxifloxacin Eye Drops", "Vigamox", "Alcon", False, [
        ("0.5%", TP, "%"),
    ]),

    # ── Dermatologics / Topicals ──────────────────────────────────────────────
    ("Mupirocin", "Bactroban", "GSK", False, [
        ("2% ointment", TP, "%"), ("2% cream", TP, "%"),
    ]),
    ("Benzoyl Peroxide", "Benzac", "Galderma", False, [
        ("2.5%", TP, "%"), ("5%", TP, "%"), ("10%", TP, "%"),
    ]),
    ("Tretinoin", "Retin-A", "Janssen", False, [
        ("0.025%", TP, "%"), ("0.05%", TP, "%"), ("0.1%", TP, "%"),
    ]),
    ("Calamine Lotion", "Lacto Calamine", "Piramal", False, [
        ("8%", TP, "%"),
    ]),
    ("Salicylic Acid", "Duofilm", "Stiefel", False, [
        ("2%", TP, "%"), ("5%", TP, "%"), ("10%", TP, "%"), ("17%", TP, "%"),
    ]),
    ("Permethrin", "Elimite", "Allergan", False, [
        ("1%", TP, "%"), ("5%", TP, "%"),
    ]),
    ("Lindane", "Kwell", "Reed & Carnrick", False, [
        ("1%", TP, "%"),
    ]),
    ("Silver Sulfadiazine", "Flamazine", "Smith & Nephew", False, [
        ("1%", TP, "%"),
    ]),
    ("Coal Tar", "T-Gel", "Neutrogena", False, [
        ("1%", TP, "%"), ("2%", TP, "%"),
    ]),
    ("Povidone Iodine", "Betadine", "Mundipharma", False, [
        ("5%", TP, "%"), ("10%", TP, "%"),
    ]),

    # ── Cardiovascular – Cardiac glycosides / Other ───────────────────────────
    ("Digoxin", "Lanoxin", "GSK", False, [
        ("0.0625mg", T, "mg"), ("0.125mg", T, "mg"), ("0.25mg", T, "mg"),
        ("0.05mg/ml", L, "mg"), ("0.25mg/ml", IN, "mg"),
    ]),
    ("Amiodarone", "Cordarone", "Wyeth", False, [
        ("100mg", T, "mg"), ("200mg", T, "mg"), ("50mg/ml", IN, "mg"),
    ]),
    ("Sotalol", "Betapace", "Berlex", False, [
        ("40mg", T, "mg"), ("80mg", T, "mg"), ("120mg", T, "mg"), ("160mg", T, "mg"),
    ]),
    ("Adenosine", "Adenocard", "Astellas", False, [
        ("3mg/ml", IN, "mg"),
    ]),
    ("Isosorbide Mononitrate", "Imdur", "AstraZeneca", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"), ("30mg", T, "mg"),
        ("60mg OROS", T, "mg"),
    ]),
    ("Isosorbide Dinitrate", "Isordil", "Wyeth", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("1mg/ml", IN, "mg"),
    ]),
    ("Glyceryl Trinitrate", "Nitrolingual", "G. Pohl-Boskamp", False, [
        ("0.4mg/dose spray", T, "mg"), ("0.5mg sublingual", T, "mg"),
        ("5mg/24h patch", TP, "mg"), ("25mg/ml", IN, "mg"),
    ]),
    ("Dopamine", "Intropin", "Pfizer", False, [
        ("40mg/ml", IN, "mg"), ("160mg/ml", IN, "mg"),
    ]),
    ("Dobutamine", "Dobutrex", "Lilly", False, [
        ("12.5mg/ml", IN, "mg"),
    ]),
    ("Noradrenaline", "Levophed", "Sanofi", False, [
        ("1mg/ml", IN, "mg"),
    ]),
    ("Adrenaline", "Epipen", "Mylan", False, [
        ("0.1mg/ml", IN, "mg"), ("1mg/ml", IN, "mg"),
        ("0.3mg auto-injector", IN, "mg"),
    ]),

    # ── Anaesthetics / Sedatives ──────────────────────────────────────────────
    ("Ketamine", "Ketalar", "Pfizer", True, [
        ("10mg/ml", IN, "mg"), ("50mg/ml", IN, "mg"), ("100mg/ml", IN, "mg"),
    ]),
    ("Propofol", "Diprivan", "AstraZeneca", False, [
        ("10mg/ml", IN, "mg"),
    ]),
    ("Thiopental", "Pentothal", "Abbott", True, [
        ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"),
    ]),
    ("Midazolam", "Versed", "Roche", True, [
        ("1mg/ml", IN, "mg"), ("5mg/ml", IN, "mg"),
        ("2mg/ml oral", L, "mg"),
    ]),
    ("Halothane", "Fluothane", "AstraZeneca", False, [
        ("250ml", IN, "ml"),
    ]),
    ("Isoflurane", "Forane", "Abbott", False, [
        ("100ml", IN, "ml"),
    ]),
    ("Succinylcholine", "Anectine", "GSK", False, [
        ("20mg/ml", IN, "mg"),
    ]),
    ("Atracurium", "Tracrium", "GSK", False, [
        ("10mg/ml", IN, "mg"),
    ]),
    ("Lignocaine", "Xylocaine", "AstraZeneca", False, [
        ("1%", IN, "%"), ("2%", IN, "%"), ("4%", IN, "%"),
        ("2% jelly", TP, "%"), ("10% spray", TP, "%"),
    ]),
    ("Bupivacaine", "Marcaine", "AstraZeneca", False, [
        ("0.25%", IN, "%"), ("0.5%", IN, "%"), ("0.75%", IN, "%"),
    ]),

    # ── Methylphenidate / ADHD ────────────────────────────────────────────────
    ("Methylphenidate", "Ritalin", "Novartis", True, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("20mg", T, "mg"),
        ("18mg ER", T, "mg"), ("36mg ER", T, "mg"), ("54mg ER", T, "mg"),
    ]),

    # ── Oxytocics / Uterotonic ────────────────────────────────────────────────
    ("Oxytocin", "Syntocinon", "Novartis", False, [
        ("5IU/ml", IN, "IU"), ("10IU/ml", IN, "IU"),
    ]),
    ("Ergometrine", "Ergotrate", "Lilly", False, [
        ("200mcg", T, "mcg"), ("500mcg/ml", IN, "mcg"),
    ]),
    ("Methylergometrine", "Methergine", "Novartis", False, [
        ("0.125mg", T, "mg"), ("0.2mg/ml", IN, "mg"),
    ]),

    # ── Antiretrovirals / Additional ──────────────────────────────────────────
    ("Atazanavir", "Reyataz", "BMS", False, [
        ("100mg", C, "mg"), ("150mg", C, "mg"), ("200mg", C, "mg"), ("300mg", C, "mg"),
    ]),
    ("Lopinavir + Ritonavir", "Kaletra", "Abbott", False, [
        ("200mg/50mg", T, "mg"), ("100mg/25mg", T, "mg"),
        ("400mg/100mg/5ml", L, "mg"),
    ]),
    ("Dolutegravir", "Tivicay", "ViiV Healthcare", False, [
        ("10mg", T, "mg"), ("25mg", T, "mg"), ("50mg", T, "mg"),
    ]),
    ("Emtricitabine", "Emtriva", "Gilead", False, [
        ("200mg", C, "mg"), ("10mg/ml", L, "mg"),
    ]),

    # ── Progestogens / Contraceptives ─────────────────────────────────────────
    ("Levonorgestrel", "Plan B", "Duramed", False, [
        ("0.75mg", T, "mg"), ("1.5mg", T, "mg"),
    ]),
    ("Norethisterone", "Primolut N", "Bayer", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"),
    ]),
    ("Medroxyprogesterone", "Provera", "Pfizer", False, [
        ("2.5mg", T, "mg"), ("5mg", T, "mg"), ("10mg", T, "mg"),
        ("150mg/ml", IN, "mg"),
    ]),
    ("Ethinylestradiol + Levonorgestrel", "Nordette", "Wyeth", False, [
        ("30mcg/150mcg", T, "mcg"),
    ]),
    ("Ethinylestradiol + Norethisterone", "Ovral-L", "Wyeth", False, [
        ("20mcg/1mg", T, "mcg"),
    ]),

    # ── Osteoporosis / Bone ───────────────────────────────────────────────────
    ("Alendronate", "Fosamax", "MSD", False, [
        ("5mg", T, "mg"), ("10mg", T, "mg"), ("35mg", T, "mg"), ("70mg", T, "mg"),
    ]),
    ("Risedronate", "Actonel", "P&G/Sanofi", False, [
        ("5mg", T, "mg"), ("35mg", T, "mg"), ("150mg", T, "mg"),
    ]),
    ("Zoledronic Acid", "Zometa", "Novartis", False, [
        ("4mg/5ml", IN, "mg"), ("5mg/100ml", IN, "mg"),
    ]),
    ("Calcitonin", "Miacalcin", "Novartis", False, [
        ("100IU/ml", IN, "IU"), ("200IU/dose nasal", TP, "IU"),
    ]),

    # ── Oncology (basic WHO EML) ──────────────────────────────────────────────
    ("Cyclophosphamide", "Endoxan", "Baxter", False, [
        ("50mg", T, "mg"), ("500mg/vial", IN, "mg"), ("1g/vial", IN, "mg"),
    ]),
    ("Doxorubicin", "Adriamycin", "Pfizer", False, [
        ("10mg/5ml", IN, "mg"), ("50mg/25ml", IN, "mg"),
    ]),
    ("Cisplatin", "Platinol", "BMS", False, [
        ("10mg/20ml", IN, "mg"), ("50mg/100ml", IN, "mg"),
    ]),
    ("Carboplatin", "Paraplatin", "BMS", False, [
        ("50mg/5ml", IN, "mg"), ("150mg/15ml", IN, "mg"), ("450mg/45ml", IN, "mg"),
    ]),
    ("Fluorouracil", "Adrucil", "APP", False, [
        ("500mg/10ml", IN, "mg"),
    ]),
    ("Vincristine", "Oncovin", "Lilly", False, [
        ("1mg/ml", IN, "mg"),
    ]),
    ("Paclitaxel", "Taxol", "BMS", False, [
        ("30mg/5ml", IN, "mg"), ("100mg/16.7ml", IN, "mg"), ("300mg/50ml", IN, "mg"),
    ]),
    ("Imatinib", "Gleevec", "Novartis", False, [
        ("100mg", T, "mg"), ("400mg", T, "mg"),
    ]),
    ("Tamoxifen", "Nolvadex", "AstraZeneca", False, [
        ("10mg", T, "mg"), ("20mg", T, "mg"),
    ]),
    ("Anastrozole", "Arimidex", "AstraZeneca", False, [
        ("1mg", T, "mg"),
    ]),

    # ── Misc / Emergency ─────────────────────────────────────────────────────
    ("Naloxone", "Narcan", "Endo", False, [
        ("0.4mg/ml", IN, "mg"), ("1mg/ml", IN, "mg"),
        ("4mg/0.1ml nasal", IN, "mg"),
    ]),
    ("Flumazenil", "Romazicon", "Roche", False, [
        ("0.1mg/ml", IN, "mg"),
    ]),
    ("Atropine", "AtroPen", "Meridian", False, [
        ("0.5mg", T, "mg"), ("0.6mg/ml", IN, "mg"), ("1mg/ml", IN, "mg"),
    ]),
    ("Sodium Bicarbonate", "Sodium Bicarb", "B. Braun", False, [
        ("500mg", T, "mg"), ("8.4%", IN, "%"),
    ]),
    ("Dextrose", "Dextrose Injection", "Baxter", False, [
        ("5%", IN, "%"), ("10%", IN, "%"), ("25%", IN, "%"), ("50%", IN, "%"),
    ]),
    ("Normal Saline", "Normal Saline", "Baxter", False, [
        ("0.9%", IN, "%"),
    ]),
    ("Ringer's Lactate", "Lactated Ringer's", "Baxter", False, [
        ("500ml", IN, "ml"), ("1000ml", IN, "ml"),
    ]),
    ("Albumin", "Albuminar", "CSL Behring", False, [
        ("4%", IN, "%"), ("5%", IN, "%"), ("20%", IN, "%"), ("25%", IN, "%"),
    ]),
    ("Heparin Flush", "Hepflush", "Wyeth", False, [
        ("10IU/ml", IN, "IU"), ("100IU/ml", IN, "IU"),
    ]),
    ("Potassium Permanganate", "Permitabs", "Alliance", False, [
        ("400mg tablet (dissolve)", T, "mg"),
    ]),
]


# ─────────────────────────────────────────────────────────────────────────────
# Insert logic
# ─────────────────────────────────────────────────────────────────────────────

def seed() -> None:
    db = SessionLocal()
    inserted = 0
    skipped  = 0

    try:
        for generic_name, brand_name, manufacturer, is_controlled, entries in DRUGS:
            for strength, drug_type, unit in entries:
                # Dedup check
                existing = (
                    db.query(DrugMaster)
                    .filter(
                        DrugMaster.generic_name.ilike(generic_name),
                        DrugMaster.strength.ilike(strength),
                        DrugMaster.clinic_id.is_(None),
                    )
                    .first()
                )
                if existing:
                    skipped += 1
                    continue

                drug = DrugMaster(
                    drug_id=uuid4(),
                    drug_name=brand_name,
                    generic_name=generic_name,
                    drug_type=drug_type,
                    manufacturer=manufacturer,
                    strength=strength,
                    unit=unit,
                    is_controlled_substance=is_controlled,
                    clinic_id=None,
                    is_active=True,
                )
                db.add(drug)
                inserted += 1

                # Flush every 100 rows to avoid huge memory usage
                if inserted % 100 == 0:
                    try:
                        db.flush()
                    except IntegrityError:
                        db.rollback()

        db.commit()
        print(f"Done — inserted {inserted}, skipped {skipped} (duplicates).")
        print(f"Total drugs in DB: {db.query(DrugMaster).count()}")

    except Exception as exc:
        db.rollback()
        print(f"ERROR: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
