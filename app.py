import requests
import csv
import os
import re
import hashlib
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from flask import Flask, request, render_template_string, session, jsonify
from difflib import get_close_matches

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")

# ==========================================
# 1. FILE CONFIGURATION
# ==========================================
HERB_INFO_CSV = "Ayurvedic Medicines.csv"
REMEDY_CSV = "Medicinal Plants and Their Uses - Medicinal Plants and Their Uses.csv"

# Global Databases (Will hold merged data)
HERB_DETAILS_DB = []
MEDICAL_DB = {}

# ==========================================
# 2. MASSIVE HERB REACTION DB (150+ Herbs)
# ==========================================
HERB_REACTION_DB = {
    # --- A ---
    "acacia": {"energy": "Cooling", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Good for bleeding gums."},
    "aconite": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Toxic; use purified only."},
    "ajwain": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Instant gas relief."},
    "aloe vera": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Vata", "Kapha"], "tip": "Cooling but causes stiffness in Vata."},
    "almond": {"energy": "Warm", "good_for": ["Vata", "Pitta"], "bad_for": ["Kapha"], "tip": "Soak overnight for Pitta."},
    "amla": {"energy": "Cooling", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Best Vitamin C source."},
    "anise": {"energy": "Warm", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Digestive aid."},
    "arjuna": {"energy": "Cooling", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Heart tonic."},
    "asafoetida": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Prevents bloating."},
    "ashoka": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Uterine tonic."},
    "ashwagandha": {"energy": "Warm", "good_for": ["Vata"], "bad_for": ["Kapha"], "tip": "Strength builder; heavy to digest."},
    "asparagus": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Nutritive."},
    
    # --- B ---
    "bael": {"energy": "Heating", "good_for": ["Vata", "Kapha"], "bad_for": [], "tip": "Binds stool in dysentery."},
    "bala": {"energy": "Cold", "good_for": ["Vata", "Pitta"], "bad_for": ["Kapha"], "tip": "Nerve strength."},
    "bamboo": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "High silica content."},
    "banyan": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Astringent for wounds."},
    "barley": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Diuretic and drying."},
    "basil": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Boosts immunity."},
    "bay leaf": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Digestive spice."},
    "betel leaf": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Stimulant."},
    "bibhitaki": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Vata"], "tip": "Throat health."},
    "bitter gourd": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Lowers blood sugar."},
    "black pepper": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Clears mucus instantly."},
    "black salt": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Improves appetite."},
    "brahmi": {"energy": "Cooling", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Brain tonic."},
    "bhringraj": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Hair growth."},

    # --- C ---
    "camphor": {"energy": "Cooling", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Respiratory aid."},
    "cardamom": {"energy": "Cooling", "good_for": ["Pitta", "Vata"], "bad_for": [], "tip": "Stops nausea."},
    "carom": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Gas relief."},
    "cassia": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Antifungal."},
    "castor": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Strong purgative."},
    "catechu": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Oral health."},
    "chamomile": {"energy": "Cooling", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Calming tea."},
    "chickpea": {"energy": "Dry", "good_for": ["Kapha"], "bad_for": ["Vata"], "tip": "Drying protein."},
    "chili": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Increases internal heat."},
    "chirata": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Bitter tonic for fever."},
    "chitrak": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Increases digestive fire."},
    "cinnamon": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Improves circulation."},
    "clove": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Toothache relief."},
    "coconut": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Nutritive and cooling."},
    "coriander": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Vata"], "tip": "Cooling digestive."},
    "cumin": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Standard digestive."},
    "curry leaf": {"energy": "Warm", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Prevents greying."},

    # --- D - G ---
    "dandelion": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Vata"], "tip": "Liver detox."},
    "daruharidra": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Eye infections."},
    "dates": {"energy": "Cold", "good_for": ["Vata", "Pitta"], "bad_for": ["Kapha"], "tip": "Instant energy."},
    "dill": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Colic relief."},
    "drumstick": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Mineral rich."},
    "eucalyptus": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Decongestant."},
    "fennel": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": [], "tip": "Safe for all ages."},
    "fenugreek": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Controls diabetes."},
    "flaxseed": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Omega 3 source."},
    "garlic": {"energy": "Very Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Heart health; avoid in acidity."},
    "ginger": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Universal medicine."},
    "gokshura": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Kidney tonic."},
    "gotu kola": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Vata"], "tip": "Memory aid."},
    "guduchi": {"energy": "Warm", "good_for": ["Tridosha"], "bad_for": [], "tip": "Best immunity booster."},
    "guggulu": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Lowers cholesterol."},
    "gymnema": {"energy": "Cooling", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Sugar destroyer (Gudmar)."},

    # --- H - M ---
    "haritaki": {"energy": "Warm", "good_for": ["Tridosha"], "bad_for": [], "tip": "Mild laxative."},
    "henna": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Vata"], "tip": "Cooling dye."},
    "hibiscus": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Hair conditioner."},
    "hing": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Anti-bloating."},
    "honey": {"energy": "Warm", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Scrapes fat; do not heat."},
    "isabgol": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Bulk laxative."},
    "jaggery": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Blood builder."},
    "jamun": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Diabetes control."},
    "jasmine": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Cooling mood lifter."},
    "jatamansi": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Sleep aid."},
    "kalmegh": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Liver detox."},
    "kanchanar": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Thyroid health."},
    "katuki": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Liver flush."},
    "khadira": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Skin diseases."},
    "kutaj": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Stops dysentery."},
    "lemon": {"energy": "Warm", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Digestion stimulant."},
    "licorice": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Heals ulcers."},
    "lodhra": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Female tonic."},
    "long pepper": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Lung rejuvenator."},
    "lotus": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Calming."},
    "manjistha": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Blood purifier."},
    "mint": {"energy": "Cooling", "good_for": ["Pitta"], "bad_for": ["Vata"], "tip": "Nausea relief."},
    "moringa": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Superfood."},
    "mustard": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Heating oil."},

    # --- N - Z ---
    "neem": {"energy": "Cold/Dry", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Strong antiseptic."},
    "nirgundi": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Pain relief."},
    "nutmeg": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Sedative in milk."},
    "onion": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Libido booster."},
    "papaya": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Digestive enzyme."},
    "pippali": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Respiratory care."},
    "pomegranate": {"energy": "Warm", "good_for": ["Tridosha"], "bad_for": [], "tip": "Heart and blood tonic."},
    "psyllium": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Fiber source."},
    "punarnava": {"energy": "Warm", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Kidney renewal."},
    "raisin": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Cures thirst."},
    "rasna": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Back pain specialist."},
    "rose": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Heart cooling."},
    "saffron": {"energy": "Hot", "good_for": ["Tridosha"], "bad_for": [], "tip": "Complexion enhancer."},
    "salt": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta", "Kapha"], "tip": "Retains water."},
    "sandalwood": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Vata"], "tip": "Prickly heat relief."},
    "sariva": {"energy": "Cold", "good_for": ["Pitta"], "bad_for": ["Kapha"], "tip": "Cooling blood purifier."},
    "senna": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Strong laxative."},
    "sesame": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Bone strength."},
    "shallaki": {"energy": "Hot", "good_for": ["Vata", "Kapha"], "bad_for": ["Pitta"], "tip": "Joint health."},
    "shatavari": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Hormone balance."},
    "shilajit": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Stamina builder."},
    "shankhpushpi": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Memory booster."},
    "soapnut": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Natural cleaner."},
    "tamarind": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Digestive sourness."},
    "triphala": {"energy": "Balanced", "good_for": ["Tridosha"], "bad_for": [], "tip": "Daily detox."},
    "tulsi": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Adaptogen."},
    "turmeric": {"energy": "Warm", "good_for": ["Tridosha"], "bad_for": [], "tip": "Anti-inflammatory."},
    "valerian": {"energy": "Warm", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Sedative."},
    "vasa": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Bleeding disorders."},
    "vidanga": {"energy": "Hot", "good_for": ["Kapha", "Vata"], "bad_for": ["Pitta"], "tip": "Worms."},
    "vijaysar": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Diabetes cup."},
    "walnut": {"energy": "Hot", "good_for": ["Vata"], "bad_for": ["Pitta"], "tip": "Brain food."},
    "wheatgrass": {"energy": "Cold", "good_for": ["Pitta", "Kapha"], "bad_for": ["Vata"], "tip": "Blood builder."},
    "wintergreen": {"energy": "Hot", "good_for": ["Kapha"], "bad_for": ["Pitta"], "tip": "Pain oil."},
    "yashtimadhu": {"energy": "Cold", "good_for": ["Pitta", "Vata"], "bad_for": ["Kapha"], "tip": "Voice quality."}
}

# ==========================================
# 3. MASSIVE MEDICAL DB (400+ ENTRIES)
# ==========================================
BACKUP_MEDICAL_DB = {
    # --- 1. RESPIRATORY (50+) ---
    "cough": ["Respiratory", "Tulsi Tea", "Drink warm."],
    "dry cough": ["Respiratory", "Licorice", "Chew stick."],
    "wet cough": ["Respiratory", "Vasa", "Leaf juice."],
    "chronic cough": ["Respiratory", "Kantakari", "Decoction."],
    "whooping cough": ["Respiratory", "Ginger", "Juice with honey."],
    "asthma": ["Respiratory", "Bharangi", "Root powder."],
    "bronchitis": ["Respiratory", "Pushkarmool", "Honey paste."],
    "acute bronchitis": ["Respiratory", "Vasa", "Juice."],
    "chronic bronchitis": ["Respiratory", "Somlata", "Powder."],
    "breathlessness": ["Respiratory", "Camphor", "Inhale."],
    "common cold": ["Respiratory", "Ginger", "Tea."],
    "head cold": ["Respiratory", "Black Pepper", "Milk."],
    "chest cold": ["Respiratory", "Mustard Oil", "Rub."],
    "running nose": ["Respiratory", "Vacha", "Inhale."],
    "blocked nose": ["Respiratory", "Eucalyptus", "Steam."],
    "sinusitis": ["Respiratory", "Shadbindu Oil", "Nasya."],
    "frontal sinusitis": ["Respiratory", "Ginger", "Paste on head."],
    "sore throat": ["Respiratory", "Turmeric", "Gargle."],
    "strep throat": ["Respiratory", "Neem", "Gargle."],
    "hoarseness": ["Respiratory", "Khadira", "Chew."],
    "laryngitis": ["Respiratory", "Licorice", "Chew."],
    "tonsillitis": ["Respiratory", "Salt Water", "Gargle."],
    "allergic rhinitis": ["Respiratory", "Haridra", "Milk."],
    "hay fever": ["Respiratory", "Guduchi", "Powder."],
    "dust allergy": ["Respiratory", "Tulsi", "Daily."],
    "pollen allergy": ["Respiratory", "Neem", "Leaf."],
    "pneumonia": ["Respiratory", "Garlic", "Milk."],
    "tuberculosis": ["Respiratory", "Garlic", "Daily."],
    "hiccups": ["Respiratory", "Cardamom", "Chew."],
    "sneezing": ["Respiratory", "Ginger", "Tea."],
    "snoring": ["Respiratory", "Ghee", "Nasal drops."],
    
    # --- 2. DIGESTIVE (60+) ---
    "indigestion": ["Digestive", "Ginger+Salt", "Eat."],
    "dyspepsia": ["Digestive", "Cumin", "Water."],
    "acid dyspepsia": ["Digestive", "Amla", "Powder."],
    "constipation": ["Digestive", "Triphala", "Warm water."],
    "chronic constipation": ["Digestive", "Castor Oil", "Milk."],
    "gas": ["Digestive", "Hing", "Warm water."],
    "flatulence": ["Digestive", "Ajwain", "Chew."],
    "bloating": ["Digestive", "Fennel", "Tea."],
    "acidity": ["Digestive", "Amla", "Juice."],
    "heartburn": ["Digestive", "Coriander", "Water."],
    "gerd": ["Digestive", "Shatavari", "Milk."],
    "acid reflux": ["Digestive", "Cold Milk", "Sip."],
    "piles": ["Digestive", "Buttermilk", "Drink."],
    "bleeding piles": ["Digestive", "Nagakeshar", "Butter."],
    "fissure": ["Digestive", "Jatyadi Ghrita", "Apply."],
    "diarrhea": ["Digestive", "Pomegranate", "Peel tea."],
    "dysentery": ["Digestive", "Kutaj", "Bark."],
    "ibs": ["Digestive", "Bilva", "Fruit."],
    "colitis": ["Digestive", "Licorice", "Water."],
    "peptic ulcer": ["Digestive", "Amla", "Juice."],
    "gastric ulcer": ["Digestive", "Banana", "Eat."],
    "vomiting": ["Digestive", "Cardamom", "Chew."],
    "nausea": ["Digestive", "Ginger", "Chew."],
    "morning sickness": ["Digestive", "Lemon", "Smell."],
    "travel sickness": ["Digestive", "Ginger", "Hold in mouth."],
    "stomach pain": ["Digestive", "Dill", "Chew."],
    "colic": ["Digestive", "Hing", "Navel."],
    "worm infestation": ["Digestive", "Vidanga", "Honey."],
    "pinworms": ["Digestive", "Vidanga", "Powder."],
    "tapeworms": ["Digestive", "Pumpkin Seeds", "Eat."],
    "loss of appetite": ["Digestive", "Chitrak", "Powder."],
    "thirst": ["Digestive", "Vetiver", "Water."],
    "food poisoning": ["Digestive", "Charcoal", "Consult."],
    
    # --- 3. LIVER & METABOLIC (40+) ---
    "jaundice": ["Liver", "Bhumyamalaki", "Plant juice."],
    "hepatitis": ["Liver", "Kalmegh", "Decoction."],
    "fatty liver": ["Liver", "Aloe Vera", "Juice."],
    "liver cirrhosis": ["Liver", "Punarnava", "Support."],
    "gallstones": ["Liver", "Pashanbheda", "Tea."],
    "diabetes": ["Metabolic", "Karela", "Juice."],
    "diabetes type 2": ["Metabolic", "Turmeric+Amla", "Mix."],
    "high blood sugar": ["Metabolic", "Gudmar", "Chew."],
    "obesity": ["Metabolic", "Honey+Water", "Morning."],
    "weight gain": ["Metabolic", "Banana", "Milk."],
    "thyroid": ["Metabolic", "Coriander", "Water."],
    "hypothyroid": ["Metabolic", "Kanchanar", "Guggulu."],
    "hyperthyroid": ["Metabolic", "Shankhpushpi", "Syrup."],
    "high cholesterol": ["Metabolic", "Garlic", "Raw."],
    "high triglycerides": ["Metabolic", "Arjuna", "Tea."],
    "uric acid": ["Metabolic", "Giloy", "Juice."],
    "gout": ["Metabolic", "Guduchi", "Stem."],
    
    # --- 4. JOINTS & BONES (50+) ---
    "arthritis": ["Joints", "Nirgundi", "Oil."],
    "osteoarthritis": ["Joints", "Shallaki", "Resin."],
    "rheumatoid arthritis": ["Joints", "Castor Oil", "Drink."],
    "back pain": ["Joints", "Mahanarayan Oil", "Rub."],
    "sciatica": ["Nerves", "Rasna", "Tea."],
    "spondylitis": ["Joints", "Ashwagandha", "Daily."],
    "cervical spondylosis": ["Joints", "Greeva Basti", "Therapy."],
    "frozen shoulder": ["Joints", "Nasya", "Drops."],
    "knee pain": ["Joints", "Castor Leaf", "Wrap."],
    "knee swelling": ["Joints", "Turmeric", "Paste."],
    "osteoporosis": ["Bones", "Sesame", "Chew."],
    "weak bones": ["Bones", "Praval", "Calcium."],
    "fracture": ["Bones", "Cissus", "Paste."],
    "sprain": ["Muscles", "Tamarind Leaf", "Paste."],
    "muscle cramp": ["Muscles", "Salt", "Water."],
    "muscle pain": ["Muscles", "Wintergreen", "Oil."],
    "fibromyalgia": ["Muscles", "Ashwagandha", "Milk."],
    "heel pain": ["Joints", "Calotropis", "Warm leaf."],
    "tennis elbow": ["Joints", "Ice/Heat", "Alternate."],
    
    # --- 5. SKIN (60+) ---
    "acne": ["Skin", "Neem", "Paste."],
    "pimples": ["Skin", "Sandalwood", "Paste."],
    "scars": ["Skin", "Kumkumadi", "Oil."],
    "eczema": ["Skin", "Manjistha", "Tea."],
    "psoriasis": ["Skin", "Wrightia", "Oil."],
    "ringworm": ["Skin", "Cassia", "Paste."],
    "athlete's foot": ["Skin", "Neem", "Wash."],
    "fungal infection": ["Skin", "Garlic", "Paste."],
    "itching": ["Skin", "Coconut Oil", "Apply."],
    "hives": ["Skin", "Baking Soda", "Bath."],
    "vitiligo": ["Skin", "Bakuchi", "Oil."],
    "dark circles": ["Skin", "Cucumber", "Slice."],
    "pigmentation": ["Skin", "Potato", "Juice."],
    "sunburn": ["Skin", "Aloe Vera", "Cold."],
    "wrinkles": ["Skin", "Almond Oil", "Massage."],
    "dry skin": ["Skin", "Sesame Oil", "Rub."],
    "oily skin": ["Skin", "Multani Mitti", "Pack."],
    "cracked heels": ["Skin", "Castor Oil", "Apply."],
    "burns": ["Skin", "Ghee", "Apply."],
    "minor cuts": ["Skin", "Turmeric", "Powder."],
    "corns": ["Skin", "Garlic", "Bandage."],
    "warts": ["Skin", "Fig Latex", "Drop."],
    "boils": ["Skin", "Neem", "Poultice."],
    
    # --- 6. HAIR (30+) ---
    "hair fall": ["Hair", "Bhringraj", "Oil."],
    "severe hair fall": ["Hair", "Onion", "Juice."],
    "baldness": ["Hair", "Bhringraj", "Daily."],
    "dandruff": ["Hair", "Lemon", "Rub."],
    "gray hair": ["Hair", "Amla", "Eat."],
    "premature graying": ["Hair", "Curry Leaves", "Eat."],
    "split ends": ["Hair", "Almond Oil", "Tips."],
    "dry hair": ["Hair", "Hibiscus", "Wash."],
    "lice": ["Hair", "Custard Apple", "Seed paste."],
    "thin hair": ["Hair", "Castor Oil", "Mix."],
    
    # --- 7. NERVOUS & MENTAL (40+) ---
    "stress": ["Mental", "Ashwagandha", "Milk."],
    "anxiety": ["Mental", "Brahmi", "Tea."],
    "panic attack": ["Mental", "Deep Breathe", "Pranayama."],
    "depression": ["Mental", "Jatamansi", "Smell."],
    "insomnia": ["Mental", "Nutmeg", "Milk."],
    "memory loss": ["Mental", "Shankhpushpi", "Syrup."],
    "concentration": ["Mental", "Brahmi", "Ghee."],
    "headache": ["Head", "Ginger", "Paste."],
    "migraine": ["Head", "Godanti", "Mix."],
    "vertigo": ["Head", "Amla", "Water."],
    "dizziness": ["Head", "Raisin", "Water."],
    "epilepsy": ["Nerves", "Vacha", "Ghee."],
    "paralysis": ["Nerves", "Bala", "Oil."],
    "tremors": ["Nerves", "Kaunch", "Seeds."],
    "parkinson's": ["Nerves", "Mucuna", "Powder."],
    "alzheimer's": ["Nerves", "Turmeric", "Daily."],
    
    # --- 8. HEART & BLOOD (25+) ---
    "high bp": ["Heart", "Sarpagandha", "Consult."],
    "hypertension": ["Heart", "Arjuna", "Tea."],
    "low bp": ["Heart", "Coffee", "Drink."],
    "palpitations": ["Heart", "Rose", "Jam."],
    "angina": ["Heart", "Arjuna", "Milk."],
    "anemia": ["Blood", "Pomegranate", "Eat."],
    "nose bleed": ["Blood", "Cold Water", "Head."],
    "varicose veins": ["Blood", "Gotu Kola", "Cream."],
    
    # --- 9. MEN & WOMEN (40+) ---
    "menstrual pain": ["Women", "Ashoka", "Bark."],
    "heavy period": ["Women", "Lodhra", "Powder."],
    "irregular period": ["Women", "Aloe Vera", "Pulp."],
    "pcos": ["Women", "Kanchanar", "Guggulu."],
    "white discharge": ["Women", "Rice Water", "Drink."],
    "menopause": ["Women", "Shatavari", "Root."],
    "hot flashes": ["Women", "Shatavari", "Cooling."],
    "low libido": ["Men", "Ashwagandha", "Root."],
    "sexual weakness": ["Men", "Shilajit", "Resin."],
    "premature ejaculation": ["Men", "Nutmeg", "Milk."],
    "erectile dysfunction": ["Men", "Gokshura", "Fruit."],
    "sperm count": ["Men", "Safed Musli", "Milk."],
    "prostate": ["Men", "Varuna", "Bark."],
    
    # --- 10. URINARY (20+) ---
    "kidney stones": ["Urinary", "Pashanbheda", "Tea."],
    "burning urine": ["Urinary", "Coriander", "Water."],
    "uti": ["Urinary", "Cranberry", "Juice."],
    "bed wetting": ["Urinary", "Cinnamon", "Chew."],
    "incontinence": ["Urinary", "Sesame", "Chew."],
    "fluid retention": ["Urinary", "Barley", "Water."],
    
    # --- 11. GENERAL (30+) ---
    "fever": ["General", "Giloy", "Tea."],
    "viral fever": ["General", "Tulsi", "Tea."],
    "malaria": ["General", "Kiratatikta", "Tea."],
    "typhoid": ["General", "Muktashukti", "Calcium."],
    "dengue": ["General", "Papaya Leaf", "Juice."],
    "weakness": ["General", "Dates", "Eat."],
    "fatigue": ["General", "Ashwagandha", "Milk."],
    "heat stroke": ["General", "Raw Mango", "Drink."],
    "hangover": ["General", "Lemon", "Water."],
    "mosquito bite": ["General", "Tulsi", "Rub."],
    "bee sting": ["General", "Iron", "Rub key."],
    "swelling": ["General", "Punarnava", "Tea."],
    
    # --- EAR (10+) ---
    "ear ache": ["Ear", "Garlic Oil", "Drops."],
    "ear infection": ["Ear", "Neem Oil", "Drops."],
    "tinnitus": ["Ear", "Bilva Oil", "Drops."],
    "ringing ears": ["Ear", "Ashwagandha", "Milk."],
    "ear wax": ["Ear", "Mustard Oil", "Drops."],
    "swimmer's ear": ["Ear", "Vinegar", "Wash."],
    "deafness": ["Ear", "Bael", "Oil."],
    "ear discharge": ["Ear", "Turmeric", "Milk."],
    
    # --- EYE (10+) ---
    "eye pain": ["Eye", "Rose Water", "Drops."],
    "burning eyes": ["Eye", "Coriander", "Wash."],
    "conjunctivitis": ["Eye", "Triphala", "Wash."],
    "stye": ["Eye", "Turmeric", "Paste."],
    "dry eyes": ["Eye", "Ghee", "Eyelids."],
    "weak eyesight": ["Eye", "Amla", "Eat."],
    "night blindness": ["Eye", "Moringa", "Leaf."],
    "cataract": ["Eye", "Triphala", "Ghrita."],
    "red eyes": ["Eye", "Sandalwood", "Paste."]
}

def load_data():
    """Loads CSVs and merges them into the Global DBs"""
    global HERB_DETAILS_DB, MEDICAL_DB
    
    # 1. Initialize with Backup Data
    MEDICAL_DB = BACKUP_MEDICAL_DB.copy()

    # 2. Load Herb Info (Ayurvedic Medicines.csv)
    if os.path.exists(HERB_INFO_CSV):
        try:
            with open(HERB_INFO_CSV, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    clean_row = {k.strip(): v.strip() for k, v in row.items() if k}
                    HERB_DETAILS_DB.append(clean_row)
            print(f"Loaded {len(HERB_DETAILS_DB)} herb details from {HERB_INFO_CSV}")
        except Exception as e:
            print(f"Error loading Herb CSV: {e}")

    # 3. Load Remedies (Medicinal Plants.csv)
    if os.path.exists(REMEDY_CSV):
        try:
            with open(REMEDY_CSV, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                count = 0
                for row in reader:
                    r = {k.strip(): v.strip() for k, v in row.items() if k}
                    disease = r.get('disease', '').strip().lower()
                    plant = r.get('plant_name', '').strip()
                    usage = r.get('how_to_use', '').strip()
                    
                    if disease and plant:
                        # Merge with existing logic
                        if disease in MEDICAL_DB:
                            # Append to existing
                            old_cat, old_plant, old_use = MEDICAL_DB[disease]
                            MEDICAL_DB[disease] = [old_cat, f"{old_plant}, {plant}", f"{old_use} <br>OR<br> {plant}: {usage}"]
                        else:
                            MEDICAL_DB[disease] = ["General", plant, usage]
                        count += 1
            print(f"Loaded {count} remedies from {REMEDY_CSV}")
        except Exception as e:
            print(f"Error loading Remedy CSV: {e}")

# Load data immediately
load_data()

# ==========================================
# 4. ANALYSIS DB (Body Types)
# ==========================================
ANALYSIS_DB = {
    "Vata": { "title": "🍃 Vata (Air)", "desc": "Dry, Cold, Light. You need Warmth.", "bad": "Raw Salads, Cold Drinks", "good": "Sesame Oil, Ginger" },
    "Pitta": { "title": "🔥 Pitta (Fire)", "desc": "Hot, Sharp, Oily. You need Cooling.", "bad": "Chili, Sour Yogurt", "good": "Ghee, Coconut" },
    "Kapha": { "title": "💧 Kapha (Earth)", "desc": "Heavy, Cold, Stable. You need Stimulation.", "bad": "Cheese, Sweets", "good": "Spices, Honey" }
}

# ==========================================
# 5. UI TEMPLATE
# ==========================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dr. Herbal AI</title>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        :root { --primary: #4CAF50; --bg: #f0f2f5; --bot: #fff; --user: #DCF8C6; }
        body.dark-mode { --primary: #66bb6a; --bg: #18191a; --bot: #242526; --user: #005c4b; color: white; }
        body { font-family: 'Poppins', sans-serif; background: var(--bg); margin: 0; display: flex; justify-content: center; height: 100vh; }
        .chat-container { width: 100%; max-width: 450px; background: rgba(255,255,255,0.95); display: flex; flex-direction: column; height: 95vh; box-shadow: 0 4px 20px rgba(0,0,0,0.1); border-radius: 20px; overflow: hidden; margin-top: 2vh; }
        body.dark-mode .chat-container { background: rgba(36,37,38,0.95); }
        .header { background: #2E7D32; color: white; padding: 15px; display: flex; justify-content: space-between; align-items: center; }
        .controls { display: flex; gap: 15px; font-size: 1.2rem; cursor: pointer; }
        .auth { display: flex; gap: 10px; align-items: center; }
        .auth button { border-radius: 14px; padding: 6px 10px; font-size: 0.85rem; background: rgba(255,255,255,0.18); }
        .auth button:hover { background: rgba(255,255,255,0.28); }
        .auth .user-pill { font-size: 0.85rem; padding: 4px 8px; border-radius: 999px; background: rgba(0,0,0,0.18); }
        .auth-panel { display:none; padding: 12px; background: var(--bot); border-top: 1px solid #ddd; }
        .auth-panel.show { display:block; }
        .auth-row { display:flex; gap:8px; margin-top:8px; }
        .auth-row input { flex:1; padding: 8px 10px; border-radius: 12px; border: 1px solid #ccc; }
        .auth-row .btn { padding: 8px 12px; border-radius: 12px; background: var(--primary); color: #fff; cursor: pointer; border: none; }
        .auth-help { margin-top: 6px; font-size: 0.8rem; opacity: 0.8; }
        #chat-box { flex: 1; padding: 20px; overflow-y: auto; scroll-behavior: smooth; }
        .msg { padding: 12px 16px; border-radius: 15px; margin-bottom: 10px; max-width: 92%; font-size: 0.96rem; line-height: 1.55; }
        .bot { background: var(--bot); align-self: flex-start; border-bottom-left-radius: 2px; }
        .user { background: var(--user); align-self: flex-end; margin-left: auto; border-bottom-right-radius: 2px; color: #000; }
        body.dark-mode .user { color: #e0f2f1; }
        .input-area { padding: 15px; background: var(--bot); display: flex; gap: 10px; border-top: 1px solid #ddd; }
        input { flex: 1; padding: 10px; border-radius: 20px; border: 1px solid #ccc; outline: none; }
        button { border: none; padding: 10px 15px; border-radius: 50%; cursor: pointer; background: var(--primary); color: white; }
        .alert-box { background: rgba(255, 152, 0, 0.15); border-left: 4px solid #FF9800; padding: 10px; font-size: 0.88rem; margin-top: 8px; border-radius: 6px; }
        .safe-box { background: rgba(76, 175, 80, 0.15); border-left: 4px solid #4CAF50; padding: 10px; font-size: 0.88rem; margin-top: 8px; border-radius: 6px; }
        .response-card { border: 1px solid rgba(46, 125, 50, 0.2); border-radius: 10px; padding: 10px; background: rgba(76, 175, 80, 0.06); }
        body.dark-mode .response-card { border-color: rgba(102, 187, 106, 0.4); background: rgba(102, 187, 106, 0.08); }
        .section-title { display: block; margin-top: 8px; font-weight: 600; color: #1b5e20; }
        body.dark-mode .section-title { color: #a5d6a7; }
        .hint-box { margin-top: 8px; padding: 8px; border-radius: 6px; background: rgba(33, 150, 243, 0.12); font-size: 0.88rem; }
        ul.compact-list { margin: 6px 0 6px 18px; padding: 0; }
        ul.compact-list li { margin-bottom: 4px; }
        .listening { background: #F44336 !important; animation: pulse 1.5s infinite; }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
    </style>
</head>
<body>
<div class="chat-container">
    <div class="header">
        <h3>🌿 Dr. Herbal</h3>
        <div style="display:flex; gap:12px; align-items:center;">
            <div class="auth">
                <span id="user-pill" class="user-pill" style="display:none;"></span>
                <button id="auth-toggle" onclick="toggleAuthPanel()">Login</button>
                <button id="logout-btn" onclick="logoutUser()" style="display:none;">Logout</button>
            </div>
            <div class="controls">
                <span id="mute-btn" onclick="toggleMute()">🔊</span>
                <span onclick="document.body.classList.toggle('dark-mode')">🌙</span>
            </div>
        </div>
    </div>
    <div id="auth-panel" class="auth-panel">
        <div style="font-weight:600;">Account</div>
        <div style="font-size:0.88rem; opacity:0.85;">Register once, then login. Session stays active until logout.</div>
        <div class="auth-row">
            <input id="auth-username" placeholder="Email or username" autocomplete="username">
            <input id="auth-password" placeholder="Password" type="password" autocomplete="current-password">
        </div>
        <div class="auth-help">Allowed: username (letters/numbers/_ . -) or valid email.</div>
        <div class="auth-row">
            <button class="btn" onclick="registerUser()">Register</button>
            <button class="btn" onclick="loginUser()">Login</button>
        </div>
        <div id="auth-status" style="margin-top:8px; font-size:0.88rem;"></div>
    </div>
    <div id="chat-box">
        <div class="msg bot">
            <b>Namaste!</b> 🙏<br>
            I am Dr. Herbal (400+ Diseases).<br>
            1. <b>Info</b>: "Aloe Vera plant info"<br>
            2. <b>Remedy</b>: "Remedy for migraine"<br>
            3. <b>Check</b>: "Is Neem good for me?"
        </div>
    </div>
    <div class="input-area">
        <input type="text" id="inp" placeholder="Type here..." onkeypress="if(event.key==='Enter') send()">
        <button id="mic-btn" onclick="startVoice()">🎤</button>
        <button onclick="send()">➤</button>
    </div>
</div>
<script>
    let userDosha = null; 
    let isMuted = false;
    let currentUser = null;

    function toggleAuthPanel() {
        document.getElementById("auth-panel").classList.toggle("show");
    }

    function setAuthUI(userId) {
        currentUser = userId || null;
        const pill = document.getElementById("user-pill");
        const toggle = document.getElementById("auth-toggle");
        const logoutBtn = document.getElementById("logout-btn");
        const status = document.getElementById("auth-status");
        if(currentUser) {
            pill.style.display = "inline-block";
            pill.innerText = "👤 " + currentUser;
            toggle.style.display = "none";
            logoutBtn.style.display = "inline-block";
            document.getElementById("auth-panel").classList.remove("show");
            if(status) status.innerText = "";
        } else {
            pill.style.display = "none";
            toggle.style.display = "inline-block";
            toggle.innerText = "Login";
            logoutBtn.style.display = "none";
        }
    }

    function authStatus(msg, ok=true) {
        const el = document.getElementById("auth-status");
        if(!el) return;
        el.style.color = ok ? "#2e7d32" : "#b71c1c";
        el.innerText = msg || "";
    }

    function registerUser() {
        const u = document.getElementById("auth-username").value.trim().toLowerCase();
        const p = document.getElementById("auth-password").value.trim();
        if(!u || !p) { authStatus("Enter username + password.", false); return; }
        fetch("/auth/register", { method:"POST", credentials:"same-origin", headers: {"Content-Type":"application/json"}, body: JSON.stringify({username:u, password:p}) })
            .then(r => r.json())
            .then(d => {
                if(d.ok) { setAuthUI(d.user_id); authStatus("Registered & logged in.", true); document.getElementById("auth-password").value = ""; }
                else { authStatus(d.error || "Register failed.", false); }
            }).catch(() => authStatus("Register failed.", false));
    }

    function loginUser() {
        const u = document.getElementById("auth-username").value.trim().toLowerCase();
        const p = document.getElementById("auth-password").value.trim();
        if(!u || !p) { authStatus("Enter username + password.", false); return; }
        fetch("/auth/login", { method:"POST", credentials:"same-origin", headers: {"Content-Type":"application/json"}, body: JSON.stringify({username:u, password:p}) })
            .then(r => r.json())
            .then(d => {
                if(d.ok) { setAuthUI(d.user_id); authStatus("Logged in.", true); document.getElementById("auth-password").value = ""; }
                else { authStatus(d.error || "Login failed.", false); }
            }).catch(() => authStatus("Login failed.", false));
    }

    function logoutUser() {
        fetch("/auth/logout", { method:"POST", credentials:"same-origin" })
            .then(r => r.json())
            .then(() => { setAuthUI(null); authStatus("Logged out.", true); document.getElementById("auth-password").value = ""; })
            .catch(() => authStatus("Logout failed.", false));
    }

    function loadMe() {
        fetch("/auth/me", {credentials:"same-origin"})
          .then(r => r.json())
          .then(d => setAuthUI(d.user_id))
          .catch(() => setAuthUI(null));
    }

    function toggleMute() {
        isMuted = !isMuted;
        document.getElementById("mute-btn").innerText = isMuted ? "🔇" : "🔊";
        window.speechSynthesis.cancel();
    }

    function send() {
        let txt = document.getElementById("inp").value.trim();
        if(!txt) return;
        document.getElementById("inp").value = "";
        addMsg(txt, 'user');

        let fd = new FormData();
        fd.append("msg", txt);
        if(userDosha) fd.append("dosha", userDosha);

        fetch("/chat", { method: "POST", body: fd })
        .then(r => r.json())
        .then(data => {
            if(data.dosha) userDosha = data.dosha; 
            addMsg(data.html, 'bot');
            speak(data.speech);
        });
    }

    function addMsg(html, type) {
        let d = document.createElement("div");
        d.className = "msg " + type;
        d.innerHTML = html;
        document.getElementById("chat-box").appendChild(d);
        document.getElementById("chat-box").scrollTop = 9999;
    }

    function speak(txt) {
        if(isMuted) return;
        window.speechSynthesis.cancel();
        let cleanTxt = txt.replace(/<[^>]*>/g, ''); 
        let u = new SpeechSynthesisUtterance(cleanTxt);
        let v = window.speechSynthesis.getVoices().find(x => x.name.includes("Female") || x.name.includes("US"));
        if(v) u.voice = v;
        window.speechSynthesis.speak(u);
    }

    function startVoice() {
        if (!('webkitSpeechRecognition' in window)) { alert("Use Chrome."); return; }
        let r = new webkitSpeechRecognition();
        r.lang = 'en-US';
        r.start();
        document.getElementById("mic-btn").classList.add("listening");
        r.onresult = function(e) {
            document.getElementById("inp").value = e.results[0][0].transcript;
            document.getElementById("mic-btn").classList.remove("listening");
            send();
        };
        r.onend = function() { document.getElementById("mic-btn").classList.remove("listening"); };
    }

    loadMe();
</script>
</body>
</html>
"""

SAFETY_DISCLAIMER = (
    "<div class='alert-box'>⚠️ This chatbot gives educational Ayurvedic guidance only, "
    "not emergency or personalized medical diagnosis. Consult a qualified doctor for persistent, severe, "
    "pregnancy-related, child, or chronic conditions.</div>"
)

INTENT_RULES = {
    "remedy": ["remedy", "treatment", "cure", "medicine", "home remedy", "herb for", "what to take", "what should i take"],
    "disease_info": ["what is", "definition", "symptoms of", "causes of", "causes", "symptoms", "how does", "why does"],
    "diet_plan": ["diet plan", "give me a diet plan", "diet routine", "what to eat for", "foods to eat", "only diet"],
    "workout_plan": ["workout plan", "exercise plan", "workout routine", "gym plan", "fitness plan", "only workout", "only exercise"],
    "yoga_plan": ["yoga plan", "yoga routine", "asana plan", "only yoga"],
    "general": ["hello", "hi", "hey", "namaste", "thanks", "thank you", "thx", "how are you", "who are you", "help", "what can you do"]
}

GREETING_WORDS = {"hi", "hello", "hey", "namaste", "good morning", "good evening"}
TRAINER_WORDS = {"fitness", "workout", "gym", "weight", "fat", "muscle", "bodybuilding", "lose weight", "gain weight"}
DIET_OR_EXERCISE_INTENTS = {"diet", "exercise"}
STOP_WORDS = {
    "i", "have", "has", "had", "my", "me", "is", "am", "are", "a", "an", "the", "to", "for",
    "please", "kindly", "problem", "issue", "with", "in", "on", "of", "do", "what", "should"
}

SYMPTOM_ALIASES = {
    "eye irritation": "burning eyes",
    "eyes irritation": "burning eyes",
    "irritated eyes": "burning eyes",
    "eye pain": "eye pain",
    "eye redness": "red eyes",
    "red eye": "red eyes",
    "itchy eyes": "burning eyes",
    "cold and cough": "cough",
    "stomach upset": "indigestion",
    "loose motion": "diarrhea",
    "throat pain": "sore throat",
    "head pain": "headache",
    # Hindi-English / colloquial variants
    "aankh jalan": "burning eyes",
    "ankh jalan": "burning eyes",
    "aankh me jalan": "burning eyes",
    "aankh lal": "red eyes",
    "ankh lal": "red eyes",
    "aankh dard": "eye pain",
    "sar dard": "headache",
    "sir dard": "headache",
    "pet dard": "stomach pain",
    "pet me dard": "stomach pain",
    "pet kharab": "indigestion",
    "gas problem": "gas",
    "kabz": "constipation",
    "khansi": "cough",
    "sardi": "common cold",
    "bukhar": "fever",
    "gale me dard": "sore throat",
    "gala dard": "sore throat",
    "saans me dikkat": "breathlessness",
    "saans phoolna": "breathlessness",
    "jodo ka dard": "arthritis",
    "ghutne ka dard": "knee pain",
    "peeth dard": "back pain",
    "bal jhadna": "hair fall",
    "munhase": "acne",
    "neend nahi aati": "insomnia",
    "kamjori": "weakness",
    "thakan": "fatigue",
    "jalan peshab": "burning urine",
    "peshab me jalan": "burning urine"
}

PANCHAKARMA_MAP = {
    "Vata": {"joint": "Basti", "anxiety": "Shirodhara", "constipation": "Basti"},
    "Pitta": {"skin": "Virechana", "acidity": "Virechana", "liver": "Raktamokshana"},
    "Kapha": {"obesity": "Vamana", "sinus": "Nasya", "asthma": "Vamana"}
}

PERSONALIZATION = {
    "Vata": {
        "diet": "Favor warm, cooked meals, ghee, sesame, soups; reduce cold/raw foods.",
        "routine": "Sleep and wake on a fixed schedule; use warm oil self-massage before bath.",
        "fitness": "Prefer gentle strength + restorative yoga; avoid overtraining."
    },
    "Pitta": {
        "diet": "Favor cooling foods like cucumber, coconut, sweet fruits; reduce spicy/fried foods.",
        "routine": "Include cooling breathwork and avoid intense noon workouts.",
        "fitness": "Prefer moderate gym + calming yoga to balance heat."
    },
    "Kapha": {
        "diet": "Favor light, warm, spiced meals; reduce sugar, dairy, and heavy oily foods.",
        "routine": "Start early, stay active, and avoid daytime naps.",
        "fitness": "Prefer dynamic workouts, brisk walking, and energizing yoga."
    }
}

DOSHA_YOGA_PLAN = {
    "Vata": "Yoga: Vrikshasana, Balasana, gentle Surya Namaskar, Nadi Shodhana (slow pace).",
    "Pitta": "Yoga: Moon salutations, Shashankasana, twists, Sheetali/Sheetkari breathing.",
    "Kapha": "Yoga: Dynamic Surya Namaskar, Utkatasana, Virabhadrasana, Kapalabhati (if suitable)."
}

CATEGORY_SUPPORT_PLAN = {
    "Respiratory": "Support with warm water sipping, steam inhalation, and light pranayama.",
    "Digestive": "Eat warm simple meals, avoid overeating, and include cumin/fennel water.",
    "Skin": "Hydrate well, reduce trigger foods, and support gut health.",
    "Joints": "Use gentle mobility drills and low-impact yoga with warm oil massage.",
    "Metabolic": "Prioritize regular meals, daily walking, and sugar control.",
    "Mental": "Use sleep hygiene, breathing practices, and calm evening routine.",
    "General": "Maintain hydration, simple sattvic meals, and regular sleep-wake cycle."
}

DOSHA_QUESTIONS = [
    {
        "question": "Q1/4: Which describes your body and energy most often? (a) thin/dry/restless (b) warm/intense (c) sturdy/heavy/calm",
        "score": {
            "a": "Vata", "thin": "Vata", "dry": "Vata", "restless": "Vata",
            "b": "Pitta", "warm": "Pitta", "intense": "Pitta",
            "c": "Kapha", "heavy": "Kapha", "calm": "Kapha", "sturdy": "Kapha"
        }
    },
    {
        "question": "Q2/4: Digestion and appetite? (a) irregular/gas (b) strong/often hungry (c) slow/heavy",
        "score": {
            "a": "Vata", "irregular": "Vata", "gas": "Vata",
            "b": "Pitta", "strong": "Pitta", "hungry": "Pitta",
            "c": "Kapha", "slow": "Kapha", "heavy": "Kapha"
        }
    },
    {
        "question": "Q3/4: Sleep and mind pattern? (a) light sleep/anxious (b) moderate/goal-driven (c) deep sleep/steady",
        "score": {
            "a": "Vata", "light": "Vata", "anxious": "Vata",
            "b": "Pitta", "goal": "Pitta",
            "c": "Kapha", "deep": "Kapha", "steady": "Kapha"
        }
    },
    {
        "question": "Q4/4: Climate preference? (a) like warmth (b) like cool weather (c) prefer dry/warm over damp/cold",
        "score": {
            "a": "Vata", "warmth": "Vata",
            "b": "Pitta", "cool": "Pitta",
            "c": "Kapha", "dry": "Kapha", "damp": "Kapha"
        }
    }
]

CONTEXT_STORE = defaultdict(lambda: {
    "dosha": None,
    "last_body_type": None,   # Vata/Pitta/Kapha or skinny/normal/heavy
    "last_plan_type": None,   # diet/workout/yoga (for planner follow-ups)
    "last_intent": None,
    "last_disease": None,
    "chat_history": [],   # last 5–10 messages per user
    "questionnaire": {"active": False, "index": 0, "scores": {"Vata": 0, "Pitta": 0, "Kapha": 0}},
    "trainer_mode": {
        "active": False,
        "goal": None,
        "days": None,
        "minutes": None,
        "components": {"workout", "diet", "yoga"}
    },
    # Smart planner flow for diet/workout/yoga
    "planner_mode": {
        "active": False,
        "step": 0,
        "requested_types": set(),  # subset of {"diet", "workout", "yoga"}
        "inputs": {
            "age": None,
            "gender": None,
            "body_type": None,
            "dosha": None,
            "health_conditions": None,
            "goal": None,
            "diet_preference": None,
            "experience_level": None,
            "minutes_per_day": None,
            "days": None
        }
    }
})


class SalesforceClient:
    def __init__(self):
        self.login_url = os.getenv("SF_LOGIN_URL", "https://login.salesforce.com")
        self.client_id = os.getenv("SF_CLIENT_ID", "")
        self.client_secret = os.getenv("SF_CLIENT_SECRET", "")
        self.username = os.getenv("SF_USERNAME", "")
        self.password = os.getenv("SF_PASSWORD", "")
        self.security_token = os.getenv("SF_SECURITY_TOKEN", "")
        self.object_api_name = os.getenv("SF_OBJECT_API_NAME", "Chat_History__c")
        self.fields = {
            "user_id": os.getenv("SF_FIELD_USER_ID", "user_id"),
            "message": os.getenv("SF_FIELD_MESSAGE", "message"),
            "response": os.getenv("SF_FIELD_RESPONSE", "response"),
            "dosha": os.getenv("SF_FIELD_DOSHA", "dosha"),
            "timestamp": os.getenv("SF_FIELD_TIMESTAMP", "timestamp")
        }
        self._token = None
        self._instance_url = None

    def configured(self):
        return all([self.client_id, self.client_secret, self.username, self.password])

    def _ensure_token(self):
        if self._token and self._instance_url:
            return True
        if not self.configured():
            return False
        auth_url = f"{self.login_url}/services/oauth2/token"
        payload = {
            "grant_type": "password",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "username": self.username,
            "password": f"{self.password}{self.security_token}"
        }
        try:
            res = requests.post(auth_url, data=payload, timeout=8)
            res.raise_for_status()
            data = res.json()
            self._token = data.get("access_token")
            self._instance_url = data.get("instance_url")
            return bool(self._token and self._instance_url)
        except Exception as exc:
            print(f"Salesforce auth failed: {exc}")
            return False

    def save_chat(self, user_id, message, response, dosha):
        if not self._ensure_token():
            return False
        record = {
            self.fields["user_id"]: user_id,
            self.fields["message"]: message,
            self.fields["response"]: response,
            self.fields["dosha"]: dosha or "",
            self.fields["timestamp"]: datetime.now(timezone.utc).isoformat()
        }
        url = f"{self._instance_url}/services/data/v60.0/sobjects/{self.object_api_name}/"
        headers = {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}
        try:
            res = requests.post(url, headers=headers, json=record, timeout=8)
            if res.status_code >= 400:
                print(f"Salesforce insert failed [{res.status_code}]: {res.text}")
                return False
            return True
        except Exception as exc:
            print(f"Salesforce insert exception: {exc}")
            return False

    def save_user(self, user_id, username, extra=None):
        """
        Best-effort user profile persistence to Salesforce (optional).
        Uses env vars so you can map fields without changing code.
        """
        if not self._ensure_token():
            return False
        object_api_name = os.getenv("SF_USER_OBJECT_API_NAME", "User_Profile__c")
        field_user_id = os.getenv("SF_USER_FIELD_USER_ID", "user_id")
        field_username = os.getenv("SF_USER_FIELD_USERNAME", "username")
        field_timestamp = os.getenv("SF_USER_FIELD_TIMESTAMP", "timestamp")

        record = {
            field_user_id: user_id,
            field_username: username,
            field_timestamp: datetime.now(timezone.utc).isoformat()
        }
        if isinstance(extra, dict):
            record.update(extra)

        url = f"{self._instance_url}/services/data/v60.0/sobjects/{object_api_name}/"
        headers = {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}
        try:
            res = requests.post(url, headers=headers, json=record, timeout=8)
            if res.status_code >= 400:
                print(f"Salesforce user insert failed [{res.status_code}]: {res.text}")
                return False
            return True
        except Exception as exc:
            print(f"Salesforce user insert exception: {exc}")
            return False


SF_CLIENT = SalesforceClient()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
AUTH_DB_PATH = os.getenv("AUTH_DB_PATH", "chatbot_users.db")

USERS = {}  # username -> {"salt": str, "pw_hash": str, "created_at": iso}


def init_auth_db():
    conn = sqlite3.connect(AUTH_DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                salt TEXT NOT NULL,
                pw_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _normalize_username(username):
    return (username or "").strip().lower()


def _valid_username(username):
    u = _normalize_username(username)
    if not (3 <= len(u) <= 80):
        return False
    # Support normal usernames and email-style usernames.
    username_ok = bool(re.fullmatch(r"[a-z0-9_.-]{3,40}", u))
    email_ok = bool(re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", u))
    return username_ok or email_ok


def db_get_user(username):
    if not username:
        return None
    conn = sqlite3.connect(AUTH_DB_PATH)
    try:
        cur = conn.execute(
            "SELECT username, salt, pw_hash, created_at FROM users WHERE username = ?",
            (username,)
        )
        row = cur.fetchone()
        if not row:
            return None
        return {"username": row[0], "salt": row[1], "pw_hash": row[2], "created_at": row[3]}
    finally:
        conn.close()


def db_upsert_user(username, salt, pw_hash):
    conn = sqlite3.connect(AUTH_DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO users (username, salt, pw_hash, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                salt=excluded.salt,
                pw_hash=excluded.pw_hash
            """,
            (username, salt, pw_hash, datetime.now(timezone.utc).isoformat())
        )
        conn.commit()
    finally:
        conn.close()

def _hash_password(password, salt):
    # Deterministic hashing with per-user salt (PBKDF2).
    # This is in-memory only; replace with a real DB for production.
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120000
    )
    return dk.hex()


init_auth_db()

def _get_current_user_id():
    # Session-based auth as requested; falls back to old extraction.
    uid = session.get("user_id")
    if uid:
        return str(uid)
    return extract_user_id()

def _handle_register(raw_msg, state):
    parts = raw_msg.strip().split()
    if len(parts) < 3:
        return {"html": build_structured_response("Register", "Q: Use `register <username> <password>`.", "", "", "", ""), "speech": "Use register <username> <password>."}
    username = _normalize_username(parts[1].strip())
    password = " ".join(parts[2:]).strip()
    if not username or not password:
        return {"html": build_structured_response("Register", "Provide a username and password.", "", "", "", ""), "speech": "Provide a username and password."}
    if not _valid_username(username):
        return {"html": build_structured_response("Register", "Use a valid username/email (3-80 chars; letters, numbers, _ . - or email format).", "", "", "", ""), "speech": "Please use a valid username or email."}
    if db_get_user(username):
        return {"html": build_structured_response("Register", "This username already exists. Please login.", "", "", "", ""), "speech": "Username already registered."}
    salt = os.urandom(16).hex()
    pw_hash = _hash_password(password, salt)
    USERS[username] = {"salt": salt, "pw_hash": pw_hash, "created_at": datetime.now(timezone.utc).isoformat()}
    db_upsert_user(username, salt, pw_hash)
    session["user_id"] = username
    state["last_intent"] = "auth_register"
    persist_chat(username, raw_msg, "User registered.", state.get("dosha"))
    try:
        SF_CLIENT.save_user(user_id=username, username=username)
    except Exception:
        pass
    return {"html": build_structured_response("Registered", f"Welcome, {username}! You are now logged in.", "", "", "", ""), "speech": f"Registered and logged in as {username}."}

def _handle_login(raw_msg, state):
    parts = raw_msg.strip().split()
    if len(parts) < 3:
        return {"html": build_structured_response("Login", "Q: Use `login <username> <password>`.", "", "", "", ""), "speech": "Use login <username> <password>."}
    username = _normalize_username(parts[1].strip())
    password = " ".join(parts[2:]).strip()
    rec = USERS.get(username) or db_get_user(username)
    if not rec:
        return {"html": build_structured_response("Login", "Username not found. Use `register` first.", "", "", "", ""), "speech": "Username not found. Try register first."}
    if rec["pw_hash"] != _hash_password(password, rec["salt"]):
        return {"html": build_structured_response("Login", "Incorrect password.", "", "", "", ""), "speech": "Incorrect password."}
    session["user_id"] = username
    state["last_intent"] = "auth_login"
    persist_chat(username, raw_msg, "User logged in.", state.get("dosha"))
    try:
        SF_CLIENT.save_user(user_id=username, username=username)
    except Exception:
        pass
    return {"html": build_structured_response("Logged In", f"Welcome back, {username}!", "", "", "", ""), "speech": f"Logged in as {username}."}

def _handle_logout(state):
    uid = session.get("user_id")
    session.pop("user_id", None)
    state["last_intent"] = "auth_logout"
    persist_chat(uid or "anonymous", "logout", "User logged out.", state.get("dosha"))
    return {"html": build_structured_response("Logged Out", "You have been logged out.", "", "", "", ""), "speech": "Logged out."}


@app.route("/auth/me", methods=["GET"])
def auth_me():
    return jsonify({"ok": True, "user_id": session.get("user_id")})


@app.route("/auth/register", methods=["POST"])
def auth_register():
    data = request.get_json(silent=True) or {}
    username = _normalize_username((data.get("username") or "").strip())
    password = (data.get("password") or "").strip()
    user_id = username or extract_user_id()
    state = CONTEXT_STORE[user_id]

    if not username or not password:
        return jsonify({"ok": False, "error": "Username and password are required."})
    if not _valid_username(username):
        return jsonify({"ok": False, "error": "Invalid username/email. Use 3-80 chars (username or valid email format)."})
    if db_get_user(username):
        return jsonify({"ok": False, "error": "Username already exists. Please login."})
    salt = os.urandom(16).hex()
    pw_hash = _hash_password(password, salt)
    USERS[username] = {"salt": salt, "pw_hash": pw_hash, "created_at": datetime.now(timezone.utc).isoformat()}
    db_upsert_user(username, salt, pw_hash)
    session["user_id"] = username
    try:
        SF_CLIENT.save_user(user_id=username, username=username)
    except Exception:
        pass
    persist_chat(username, "register", "User registered.", state.get("dosha"))
    return jsonify({"ok": True, "user_id": username})


@app.route("/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True) or {}
    username = _normalize_username((data.get("username") or "").strip())
    password = (data.get("password") or "").strip()

    if not username or not password:
        return jsonify({"ok": False, "error": "Username and password are required."})
    rec = USERS.get(username) or db_get_user(username)
    if not rec:
        return jsonify({"ok": False, "error": "User not found. Please register first."})
    if rec["pw_hash"] != _hash_password(password, rec["salt"]):
        return jsonify({"ok": False, "error": "Incorrect password."})
    session["user_id"] = username
    try:
        SF_CLIENT.save_user(user_id=username, username=username)
    except Exception:
        pass
    persist_chat(username, "login", "User logged in.", CONTEXT_STORE[username].get("dosha"))
    return jsonify({"ok": True, "user_id": username})


@app.route("/auth/logout", methods=["POST"])
def auth_logout():
    uid = session.get("user_id")
    session.pop("user_id", None)
    if uid:
        persist_chat(uid, "logout", "User logged out.", CONTEXT_STORE[uid].get("dosha"))
    return jsonify({"ok": True})


def normalize(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())

def fetch_wikipedia_summary(query):
    """
    Fetch a compact Wikipedia-based medical/general explainer.
    Returns a dict with: title, definition, causes, symptoms, key_facts, lines_html, success.
    Falls back to local DB (MEDICAL_DB) if Wikipedia fails, or generates general explanation.
    """
    q = (query or "").strip()
    if not q:
        return {
            "title": "General health information",
            "definition": "No query provided.",
            "causes": "Based on general knowledge.",
            "symptoms": "Based on general knowledge.",
            "key_facts": "Please ask about a specific condition or symptom.",
            "lines_html": "",
            "success": False,
            "fallback_reason": "empty_query"
        }

    def _trim_one_line(s, max_len=140):
        s = re.sub(r"\s+", " ", (s or "").strip())
        if len(s) <= max_len:
            return s
        return s[: max_len - 1].rstrip() + "…"

    def _find_sentence(sentences, patterns):
        for s in sentences:
            if re.search(patterns, s, flags=re.I):
                return s
        return None

    url = "https://en.wikipedia.org/w/api.php"
    headers = {"User-Agent": "DrHerbalChatbot/1.0 (educational)"}
    try:
        # Search first (better matching than direct titles lookup)
        search_params = {
            "action": "query",
            "list": "search",
            "srsearch": q,
            "format": "json",
            "utf8": 1,
            "utf8mb4": 1,
            "srlimit": 5
        }
        r = requests.get(url, params=search_params, headers=headers, timeout=8)
        r.raise_for_status()
        data = r.json()
        results = data.get("query", {}).get("search", []) or []
        if not results:
            raise RuntimeError("no_wikipedia_result")

        # Choose best non-misleading result for health-like queries.
        # Example: "best yoga for neck" should not land on "Yoga nidra".
        def _score_title(t):
            t = (t or "").lower()
            score = 0
            qlow = q.lower()
            # Prefer pain/body-part/condition pages over yoga styles when query is asking "for <body-part>".
            if any(x in qlow for x in ["yoga for", "best yoga for", "stretches for", "stretch for", "asana for"]):
                if "pain" in t or "injury" in t or "strain" in t or "sprain" in t or "syndrome" in t:
                    score += 6
                # Strongly avoid yoga-style pages when user is seeking a body-part solution.
                if "yoga" in t and "pain" not in t:
                    score -= 8
            # Prefer exact token overlap
            for token in re.findall(r"[a-z]+", q.lower()):
                if token and token in t:
                    score += 1
            return score

        top = max(results, key=lambda r0: _score_title(r0.get("title", "")))
        title = top.get("title") or q
        pageid = top.get("pageid")

        extract_params = {
            "action": "query",
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "redirects": 1,
            "format": "json",
        }
        if pageid:
            extract_params["pageids"] = str(pageid)
        else:
            extract_params["titles"] = title

        r2 = requests.get(url, params=extract_params, headers=headers, timeout=8)
        r2.raise_for_status()
        d2 = r2.json()
        pages = d2.get("query", {}).get("pages", {}) or {}
        page = next(iter(pages.values()), {}) if pages else {}
        extract = page.get("extract", "") or ""
        extract = re.sub(r"\[\d+\]", "", extract).strip()
        if not extract:
            raise RuntimeError("empty_wikipedia_extract")

        # Sentence splitting (simple heuristic)
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", extract) if s.strip()]
        definition = sentences[0] if sentences else f"{q} is a topic in health/medicine."
        causes = _find_sentence(sentences, r"\b(cause|causes|caused|due to)\b")
        symptoms = _find_sentence(sentences, r"\b(symptom|symptoms|manifest)\b")
        key_facts = _find_sentence(
            sentences,
            r"\b(treatment|prevention|risk|complication|diagnos|epidemiology|management|prognosis)\b"
        ) or (sentences[-1] if sentences else f"Key facts about {q}.")

        if not causes:
            causes = "Causes can vary; risk is influenced by genetics, environment, and lifestyle (general knowledge)."
        if not symptoms:
            symptoms = "Symptoms often include changes in normal function; severity and presentation vary person to person (general knowledge)."

        definition = _trim_one_line(definition)
        causes = _trim_one_line(causes)
        symptoms = _trim_one_line(symptoms)
        key_facts = _trim_one_line(key_facts, max_len=160)

        lines_html = "<br>".join([definition, causes, symptoms, key_facts])
        return {
            "title": str(title),
            "definition": definition,
            "causes": causes,
            "symptoms": symptoms,
            "key_facts": key_facts,
            "lines_html": lines_html,
            "success": True
        }
    except Exception as exc:
        # Fallback to local DB
        disease_key = find_medical_match(q)
        if disease_key and disease_key in MEDICAL_DB:
            category, plant, usage = MEDICAL_DB[disease_key]
            definition = f"{disease_key.title()} is addressed in Ayurveda under {category}."
            causes = "Often linked to lifestyle and dietary patterns that disturb doshas (based on general knowledge)."
            symptoms = "Symptoms commonly include discomfort and functional imbalance; observe your main triggers (based on general knowledge)."
            key_facts = f"Dataset remedy suggestion: {plant}."
            return {
                "title": disease_key.title(),
                "definition": _trim_one_line(definition),
                "causes": _trim_one_line(causes),
                "symptoms": _trim_one_line(symptoms),
                "key_facts": _trim_one_line(key_facts, max_len=160),
                "lines_html": "<br>".join([
                    _trim_one_line(definition),
                    _trim_one_line(causes),
                    _trim_one_line(symptoms),
                    _trim_one_line(key_facts, max_len=160)
                ]),
                "success": False,
                "fallback_reason": f"wikipedia_failed:{exc}"
            }

        # If no local match, do intelligent general explanation
        definition = f"{q} is a health topic; causes and symptoms can vary based on person and context (based on general knowledge)."
        causes = "Common contributing factors include stress, diet quality, sleep pattern, and overall health conditions."
        symptoms = "Possible symptoms may include pain, digestion changes, fatigue, or other functional changes."
        key_facts = "Use this as educational guidance; seek medical care for severe or worsening symptoms."

        return {
            "title": q,
            "definition": _trim_one_line(definition),
            "causes": _trim_one_line(causes),
            "symptoms": _trim_one_line(symptoms),
            "key_facts": _trim_one_line(key_facts, max_len=160),
            "lines_html": "<br>".join([_trim_one_line(definition), _trim_one_line(causes), _trim_one_line(symptoms), _trim_one_line(key_facts, max_len=160)]),
            "success": False,
            "fallback_reason": f"no_wikipedia_result"
        }


def fetch_gemini_summary(query):
    """
    Optional dynamic fallback using Gemini API (no training, generation only).
    Requires GEMINI_API_KEY in environment.
    """
    q = (query or "").strip()
    if not q:
        return None
    if not GEMINI_API_KEY:
        return None

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    prompt = (
        "You are a cautious health assistant.\n"
        "Return strict JSON only with keys: title, definition, causes, symptoms, key_facts.\n"
        "Rules:\n"
        "- Keep each value concise (1 line).\n"
        "- No markdown, no links.\n"
        "- If unsure, say 'based on general knowledge'.\n"
        f"User query: {q}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 400
        }
    }
    try:
        res = requests.post(url, json=payload, timeout=12)
        res.raise_for_status()
        data = res.json()
        cands = data.get("candidates", [])
        if not cands:
            return None
        txt = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
        if not txt:
            return None
        # Extract JSON object from raw model output safely.
        m = re.search(r"\{[\s\S]*\}", txt)
        if not m:
            return None
        raw_json = m.group(0)
        import json
        obj = json.loads(raw_json)
        title = str(obj.get("title", q)).strip()
        definition = str(obj.get("definition", "Based on general knowledge.")).strip()
        causes = str(obj.get("causes", "Based on general knowledge.")).strip()
        symptoms = str(obj.get("symptoms", "Based on general knowledge.")).strip()
        key_facts = str(obj.get("key_facts", "Based on general knowledge.")).strip()
        return {
            "title": title,
            "definition": definition,
            "causes": causes,
            "symptoms": symptoms,
            "key_facts": key_facts,
            "success": True,
            "source": "gemini"
        }
    except Exception as exc:
        print(f"Gemini fallback failed: {exc}")
        return None


def extract_user_id():
    provided = request.form.get("user_id", "").strip()
    if provided:
        return provided
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "anonymous"


def get_dosha_score(text):
    text = normalize(text)
    vata = sum(1 for w in ["thin", "dry", "cold", "light", "anxious", "gas", "constipation", "restless"] if w in text)
    pitta = sum(1 for w in ["hot", "sweat", "red", "anger", "acidity", "sharp", "sensitive", "burning"] if w in text)
    kapha = sum(1 for w in ["heavy", "slow", "oily", "mucus", "sleep", "weight", "sweet", "lethargy"] if w in text)
    if vata + pitta + kapha == 0:
        return None
    scores = {"Vata": vata, "Pitta": pitta, "Kapha": kapha}
    return max(scores, key=scores.get)


def detect_intent(msg):
    msg = normalize(msg)
    scores = {intent: 0 for intent in INTENT_RULES}
    for intent, keywords in INTENT_RULES.items():
        for word in keywords:
            if word in msg:
                scores[intent] += 2
        close = get_close_matches(msg, keywords, n=1, cutoff=0.72)
        if close:
            scores[intent] += 1
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "general"
    return best


def detect_intent_with_confidence(msg):
    """
    Returns (intent, confidence 0..1). Higher confidence for clear keyword overlap.
    """
    m = normalize(msg)
    scores = {intent: 0 for intent in INTENT_RULES}
    for intent, keywords in INTENT_RULES.items():
        for word in keywords:
            if word in m:
                scores[intent] += 2
        close = get_close_matches(m, keywords, n=1, cutoff=0.72)
        if close:
            scores[intent] += 1
    best = max(scores, key=scores.get)
    top = scores[best]
    sorted_vals = sorted(scores.values(), reverse=True)
    second = sorted_vals[1] if len(sorted_vals) > 1 else 0
    # confidence by separation and absolute score
    if top == 0:
        return "general", 0.0
    conf = min(1.0, 0.3 + 0.2 * top + 0.1 * max(0, top - second))
    return best, conf


def resolve_followup_message(raw_msg, state):
    """
    Expand short follow-ups using memory to improve continuity.
    e.g. 'what about diet?' -> 'diet plan for diabetes'
    """
    t = normalize(raw_msg)
    if len(t.split()) > 6:
        return raw_msg
    if t.startswith("what about") or t.startswith("and ") or t in {"diet?", "workout?", "yoga?", "and diet", "and workout", "and yoga"}:
        disease = state.get("last_disease")
        plan_type = state.get("last_plan_type")
        if "diet" in t:
            if disease:
                return f"diet plan for {disease}"
            return "diet plan"
        if "workout" in t or "exercise" in t:
            if disease:
                return f"workout plan for {disease}"
            return "workout plan"
        if "yoga" in t:
            if disease:
                return f"yoga for {disease}"
            return "yoga plan"
        if plan_type and disease:
            return f"{plan_type} plan for {disease}"
    return raw_msg


def is_casual_or_compliment_message(text):
    t = normalize(text)
    casual_terms = {
        "good", "very good", "nice", "great", "awesome", "cool", "ok", "okay",
        "well done", "thanks", "thank you", "thx", "super", "fine"
    }
    medical_markers = {
        "pain", "disease", "symptom", "remedy", "medicine", "diet", "workout",
        "yoga", "plan", "cough", "migraine", "fever", "diabetes", "acidity"
    }
    # treat short compliments/casual lines as conversational
    if t in casual_terms:
        return True
    if len(t.split()) <= 4 and any(term == t for term in casual_terms):
        return True
    if len(t.split()) <= 5 and not any(m in t for m in medical_markers):
        if any(x in t for x in ["good", "nice", "great", "awesome", "cool", "okay", "ok"]):
            return True
    return False


def extract_mentioned_herb(text):
    t = normalize(text)
    for herb in HERB_REACTION_DB.keys():
        if herb in t:
            return herb
    return None


def check_herb_reaction(herb_text, dosha):
    if not dosha:
        return ""
    found_herb = None
    for key in HERB_REACTION_DB:
        if key in herb_text.lower():
            found_herb = key
            break
    if not found_herb:
        return ""
    data = HERB_REACTION_DB[found_herb]
    if dosha in data["bad_for"]:
        return f"<div class='alert-box'>⚠️ <b>Caution for {dosha}:</b> {found_herb.title()} is {data['energy']}. {data['tip']}</div>"
    if dosha in data["good_for"] or "Tridosha" in data["good_for"]:
        return f"<div class='safe-box'>✅ <b>Great for {dosha}:</b> {found_herb.title()} is {data['energy']}. {data['tip']}</div>"
    return ""


def find_medical_match(msg):
    msg = normalize(msg)

    for alias, canonical in SYMPTOM_ALIASES.items():
        if alias in msg and canonical in MEDICAL_DB:
            return canonical

    for key in MEDICAL_DB:
        if key in msg:
            return key

    # Phrase-level fuzzy for natural sentence-style symptom queries.
    phrase_candidates = []
    for chunk in re.split(r"[,.!?;]| and | but ", msg):
        chunk = normalize(chunk)
        if chunk:
            phrase_candidates.append(chunk)
            phrase_candidates.append(chunk.replace("eyes", "eye"))
            phrase_candidates.append(chunk.replace("irritation", "irritated"))

    for phrase in phrase_candidates:
        match = get_close_matches(phrase, MEDICAL_DB.keys(), n=1, cutoff=0.66)
        if match:
            return match[0]

    # Token overlap scoring fallback.
    query_tokens = [t for t in re.findall(r"[a-z']+", msg) if t not in STOP_WORDS]
    best_key = None
    best_score = 0
    for key in MEDICAL_DB:
        key_tokens = set(re.findall(r"[a-z']+", key))
        overlap = len(key_tokens.intersection(query_tokens))
        if overlap > best_score:
            best_score = overlap
            best_key = key
    if best_key and best_score >= 1:
        return best_key
    return None


def find_herb_info_match(msg):
    for row in HERB_DETAILS_DB:
        common_name = row.get("Common Name", "").lower()
        synonyms = row.get("Synonyms", "").lower()
        latin_name = row.get("Latin Name", "").lower()
        if common_name and common_name in msg:
            return row
        if synonyms and any(s.strip() and s.strip() in msg for s in synonyms.split(",")):
            return row
        if latin_name and latin_name in msg:
            return row
    return None


def build_panchakarma(dosha, disease):
    if not dosha or not disease:
        return ""
    disease_text = disease.lower()
    for keyword, therapy in PANCHAKARMA_MAP.get(dosha, {}).items():
        if keyword in disease_text:
            return f"<div class='safe-box'>🧘 <b>Panchakarma suggestion:</b> {therapy} can be discussed with a certified Ayurvedic physician for {disease} in {dosha} imbalance.</div>"
    return ""


def start_questionnaire(state):
    state["questionnaire"] = {
        "active": True,
        "index": 0,
        "scores": {"Vata": 0, "Pitta": 0, "Kapha": 0}
    }
    return DOSHA_QUESTIONS[0]["question"]


def process_questionnaire_answer(state, msg):
    qstate = state["questionnaire"]
    current_q = DOSHA_QUESTIONS[qstate["index"]]
    answer = normalize(msg)
    matched = False
    for token, dosha in current_q["score"].items():
        if re.search(rf"\b{re.escape(token)}\b", answer):
            qstate["scores"][dosha] += 1
            matched = True
    if not matched:
        return {
            "done": False,
            "html": f"Please answer with option words from the question.<br>{current_q['question']}",
            "speech": "Please answer using options from the question."
        }
    qstate["index"] += 1
    if qstate["index"] < len(DOSHA_QUESTIONS):
        next_q = DOSHA_QUESTIONS[qstate["index"]]["question"]
        return {"done": False, "html": next_q, "speech": next_q}
    qstate["active"] = False
    detected = max(qstate["scores"], key=qstate["scores"].get)
    state["dosha"] = detected
    info = PERSONALIZATION[detected]
    html = (
        build_response_card(
            f"Dosha from questionnaire: {detected}",
            [
                ("Diet plan", f"🥗 {info['diet']}"),
                ("Workout + yoga", f"🏃 {info['fitness']}<br>🧘 {DOSHA_YOGA_PLAN[detected]}"),
                ("Daily routine", f"🕒 {info['routine']}")
            ],
            hint="Use this as your baseline for 2 weeks and observe sleep, digestion, energy, and stress."
        )
        + "<br>" + SAFETY_DISCLAIMER
    )
    return {"done": True, "dosha": detected, "html": html, "speech": f"Your dominant dosha appears to be {detected}."}


def parse_goal_from_text(msg):
    text = normalize(msg)
    # Fat/weight reduction goals
    if any(x in text for x in ["weight loss", "lose weight", "fat loss", "reduce weight", "slim", "cutting", "shred"]):
        return "weight loss"
    # Muscle/weight gain/strength goals
    if any(x in text for x in ["muscle gain", "gain muscle", "bulk", "bodybuilding", "strength gain", "weight gain", "gain weight", "put on weight", "mass gain"]):
        return "muscle gain"
    # Endurance/cardio goals
    if any(x in text for x in ["stamina", "endurance", "cardio capacity", "fitness", "overall fitness", "general fitness"]):
        return "stamina"
    # Mobility/flexibility goals
    if any(x in text for x in ["flexibility", "mobility", "stretching", "posture", "tone body", "toning"]):
        return "flexibility"
    # If user says "goal: xyz" or "my goal is xyz", softly map by key token.
    m = re.search(r"\b(?:goal(?: is)?|target(?: is)?)\s*[:\-]?\s*(.+)$", text)
    if m:
        g = m.group(1).strip()
        if "loss" in g or "fat" in g or "slim" in g:
            return "weight loss"
        if "gain" in g or "muscle" in g or "bulk" in g or "strength" in g:
            return "muscle gain"
        if "stamina" in g or "endurance" in g or "fitness" in g:
            return "stamina"
        if "flex" in g or "mobility" in g or "posture" in g or "stretch" in g or "tone" in g:
            return "flexibility"
    return None


def parse_days_and_minutes(msg):
    text = normalize(msg)
    days = None
    minutes = None

    day_match = re.search(r"\b(\d{1,2})\s*(day|days)\b", text)
    if day_match:
        days = int(day_match.group(1))
    elif "week" in text or "7-day" in text or "7 day" in text:
        days = 7

    minute_match = re.search(r"\b(\d{1,3})\s*(min|mins|minute|minutes)\b", text)
    hour_match = re.search(r"\b(\d{1,2})\s*(hour|hours|hr|hrs)\b", text)
    if minute_match:
        minutes = int(minute_match.group(1))
    elif hour_match:
        minutes = int(hour_match.group(1)) * 60

    return days, minutes


def parse_components(msg):
    text = normalize(msg)
    has_workout = any(x in text for x in ["workout", "exercise", "training", "gym"])
    has_diet = any(x in text for x in ["diet", "food", "meal", "nutrition"])
    has_yoga = "yoga" in text

    if "only workout" in text:
        return {"workout"}
    if "only diet" in text:
        return {"diet"}
    if "only yoga" in text:
        return {"yoga"}

    selected = set()
    if has_workout:
        selected.add("workout")
    if has_diet:
        selected.add("diet")
    if has_yoga:
        selected.add("yoga")
    return selected or {"workout", "diet", "yoga"}


def build_daywise_workout(goal, days, minutes):
    """
    Returns a list of per-day workout strings with bullet-like structure.
    Keep it safe and simple (no extreme prescriptions).
    """
    goal = goal or "stamina"
    warmup = [
        "5 min warm-up: brisk walk or spot march",
        "5 min warm-up: joint rotations + easy walk",
        "5 min warm-up: dynamic stretches + breathing"
    ]
    cooldown = [
        "5 min cool-down: slow walk + light stretching",
        "5 min cool-down: breathing + hamstring/calf stretch",
        "5 min cool-down: child pose + gentle mobility"
    ]

    templates = {
        "weight loss": [
            ["20–30 min brisk walk", "10 min bodyweight circuit (squats/push-ups/wall push-ups/plank)", "5 min core (dead-bug/bird-dog)"],
            ["15–20 min low-impact intervals (walk fast/slow)", "10 min glute + leg strength (lunges/sit-to-stand)", "5 min stretching"],
            ["20 min steady cardio (walk/cycle)", "10 min upper body (rows/band pull-aparts)", "5 min core"],
            ["Active recovery: 25–35 min easy walk", "Mobility: hips/ankles/shoulders", "Breathing: 2–3 min"],
        ],
        "muscle gain": [
            ["Upper body strength: push-ups/wall push-ups, rows", "Core: plank variations", "Light finisher: walk 5–10 min"],
            ["Lower body strength: squats/sit-to-stand, hip hinge", "Glutes: bridges", "Mobility: hips/ankles"],
            ["Full body: squats + rows + overhead press (light)", "Core: dead-bug", "Stretching 5 min"],
            ["Recovery: easy walk", "Mobility flow", "Breathing 3 min"],
        ],
        "stamina": [
            ["Zone-2 cardio: brisk walk/cycle", "Breathing: nasal breathing practice", "Mobility 5 min"],
            ["Intervals (gentle): 1 min faster + 2 min easy × 6", "Core: bird-dog", "Stretch 5 min"],
            ["Steady cardio: 25–40 min easy pace", "Light strength: bodyweight", "Cool-down"],
            ["Recovery walk + mobility", "Breathwork: Nadi Shodhana (if comfortable)", "Stretch"],
        ],
        "flexibility": [
            ["Mobility flow: spine + shoulders", "Hip openers: lunges/figure-4 stretch", "Breathing 3 min"],
            ["Hamstring + calf focus", "Thoracic rotation", "Neck/upper back release"],
            ["Full-body stretch + balance drills", "Ankle mobility", "Relaxation breathing"],
            ["Gentle recovery walk", "Long-hold stretches (comfortable)", "Relaxation"],
        ],
    }

    base = templates.get(goal, templates["stamina"])
    per_day = []
    target = max(15, min(180, int(minutes or 30)))
    for i in range(days):
        day_block = base[i % len(base)]
        w = warmup[i % len(warmup)]
        c = cooldown[i % len(cooldown)]
        phase = "Foundation" if i < 3 else ("Progress" if i < 7 else "Build")
        lines = [w] + day_block + [c]
        per_day.append(f"Day {i + 1} [{phase}] ({target} min): " + " • ".join(lines))
    return per_day


def build_daywise_yoga(goal, days, minutes, dosha):
    dosha_overlay = DOSHA_YOGA_PLAN.get(dosha, "Use gentle breathing and cooldown stretches.")
    yoga_templates = {
        "weight loss": "Dynamic Surya Namaskar + standing flows + cooldown breathing",
        "muscle gain": "Mobility yoga + hip openers + thoracic recovery flow",
        "stamina": "Flow yoga + pranayama (Nadi Shodhana/Bhramari) + recovery stretch",
        "flexibility": "Long-hold stretches + mobility drills + restorative asanas"
    }
    base = yoga_templates.get(goal, yoga_templates["stamina"])
    m = max(15, int((minutes or 30) * 0.35))
    focus = {
        "weight loss": [
            "Surya Namaskar (gentle rounds) + standing poses",
            "Standing flow + twists + cooldown",
            "Core stability + gentle flow",
            "Restorative + breathwork"
        ],
        "muscle gain": [
            "Mobility yoga + hip openers",
            "Shoulder + thoracic recovery flow",
            "Leg recovery + hamstring opening",
            "Restorative + breathwork"
        ],
        "stamina": [
            "Flow yoga + light backbends",
            "Twists + breathing",
            "Lower body opening + balance",
            "Restorative + pranayama"
        ],
        "flexibility": [
            "Long-hold hip openers",
            "Hamstrings + calves + spine",
            "Shoulders + chest opening",
            "Full-body gentle stretch"
        ]
    }
    base_list = focus.get(goal, focus["stamina"])
    per_day = []
    for i in range(days):
        theme = base_list[i % len(base_list)]
        per_day.append(f"Day {i + 1} ({m} min): {theme} • {base} • end with 2–3 min relaxation")
    return per_day, dosha_overlay


def build_daywise_diet(goal, days, dosha):
    dosha_hint = PERSONALIZATION.get(dosha, {}).get("diet", "Keep meals simple, balanced, and seasonal.") if dosha else "Prefer warm, freshly cooked meals and good hydration."
    goal_lines = {
        "weight loss": "High-fiber meals, controlled portions, avoid sugary drinks/snacks, early light dinner.",
        "muscle gain": "Protein-rich meals, complex carbs around workout, healthy fats, post-workout recovery meal.",
        "stamina": "Steady complex carbs, hydration + electrolytes, pre-workout snack, recovery meal.",
        "flexibility": "Anti-inflammatory foods, hydration, mineral-rich vegetables, avoid heavy processed food."
    }
    base = goal_lines.get(goal, goal_lines["stamina"])
    # Add variety across the week while keeping it practical.
    meal_templates = [
        ("Breakfast", "Warm porridge/upma/poha + fruit"),
        ("Mid-morning", "Buttermilk / herbal tea / coconut water"),
        ("Lunch", "Rice/roti + dal + seasonal sabzi + salad (as suitable)"),
        ("Evening", "Roasted chana / sprouts / light snack"),
        ("Dinner", "Light khichdi/soup + sabzi (early dinner)")
    ]
    per_day = []
    for i in range(days):
        items = []
        for label, val in meal_templates:
            items.append(f"{label}: {val}")
        phase = "Foundation" if i < 3 else ("Progress" if i < 7 else "Build")
        per_day.append(f"Day {i + 1} [{phase}]: {base} • " + " • ".join(items))
    return per_day, dosha_hint


def enhance_context_detection(state, msg, intent_guess=None):
    """
    Light rule-based enrichment of conversational memory:
    - last_disease
    - last_intent
    - last_body_type
    - last_plan_type
    """
    t = normalize(msg)

    disease_key = find_medical_match(t)
    if disease_key:
        state["last_disease"] = disease_key

    if intent_guess in {"diet_plan", "workout_plan", "yoga_plan"}:
        state["last_plan_type"] = intent_guess.replace("_plan", "").replace("workout", "workout").replace("diet", "diet").replace("yoga", "yoga")
        state["last_intent"] = intent_guess

    # Body type hints (Vata/Pitta/Kapha OR skinny/normal/heavy)
    if any(x in t for x in ["vata", "pitta", "kapha", "skinny", "normal", "heavy"]):
        state["last_body_type"] = msg
        dosha = None
        if "vata" in t or "skinny" in t or "dry" in t or "thin" in t:
            dosha = "Vata"
        elif "pitta" in t or "hot" in t or "sharp" in t:
            dosha = "Pitta"
        elif "kapha" in t or "heavy" in t or "slow" in t or "mucus" in t or "calm" in t:
            dosha = "Kapha"
        else:
            # crude default mapping for "normal"
            if "normal" in t:
                dosha = "Pitta"
        if dosha in ("Vata", "Pitta", "Kapha"):
            state["dosha"] = dosha


def _extract_focus_term(text):
    """
    Try to extract a free-form focus term from user text:
    - "best yoga for neck" -> "neck"
    - "yoga for left wrist" -> "left wrist"
    - "pain in lower back" -> "lower back"
    - "stretches for plantar fasciitis" -> "plantar fasciitis"
    Falls back to None if unclear.
    """
    t = normalize(text)
    t = re.sub(r"[?!.]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()

    patterns = [
        r"\b(?:best\s+)?(?:yoga|asana|stretches|stretch)\s+for\s+(?P<x>.+)$",
        r"\b(?:pain|ache|stiffness|tightness)\s+(?:in|of|around)\s+(?P<x>.+)$",
        r"\b(?:for)\s+(?P<x>.+)$",
    ]
    extracted = None
    for pat in patterns:
        m = re.search(pat, t)
        if m:
            extracted = (m.group("x") or "").strip()
            break

    if not extracted:
        # As a fallback, try to find the last noun-ish phrase after "my"
        m2 = re.search(r"\bmy\s+(?P<x>.+)$", t)
        if m2:
            extracted = (m2.group("x") or "").strip()

    if not extracted:
        return None

    # remove common trailing words
    extracted = re.sub(r"\b(please|today|now|suggest|recommend|good|best)\b", "", extracted).strip()
    extracted = re.sub(r"\b(exercises?|workout|plan|yoga|asana|stretches?)\b", "", extracted).strip()
    extracted = extracted.strip(" ,")

    # keep it short to avoid grabbing full sentences
    if len(extracted) > 40:
        extracted = extracted[:40].rsplit(" ", 1)[0].strip() or extracted[:40].strip()
    return extracted or None


def _is_body_part_yoga_question(text):
    t = normalize(text)
    if "yoga" not in t and "asana" not in t and "stretch" not in t:
        return False
    if any(x in t for x in ["best yoga for", "yoga for", "asana for", "stretches for", "stretch for"]):
        return True
    # also handle "x pain yoga", "yoga for x pain"
    return bool(re.search(r"\b(pain|ache|stiff|stiffness|tight)\b", t))


def _topic_for_wikipedia_from_focus(focus_term):
    """
    Convert a free-form focus term into a Wikipedia-friendly topic.
    We bias towards pain/injury topics for body-part questions.
    """
    x = (focus_term or "").strip()
    if not x:
        return None
    low = x.lower()
    if any(k in low for k in ["pain", "ache", "sprain", "strain", "injury", "headache", "migraine"]):
        return x
    # Common synonyms
    if "cervical" in low:
        return "Neck pain"
    if "lumbar" in low:
        return "Low back pain"
    return f"{x} pain"


def _dynamic_yoga_routine_for_focus(focus_term):
    """
    Dynamic, safe routine template that works for *any* focus term.
    We avoid claiming "best poses" for rare/specific conditions.
    """
    x = (focus_term or "the affected area").strip()
    return [
        f"2–3 min breathing (slow nasal breaths) to reduce tension around {x}",
        f"Gentle mobility for {x} in pain-free range (5–8 reps)",
        "Cat-Cow (gentle) for spine-friendly movement",
        "Child’s Pose (Balasana) with support if needed",
        "Finish with 2–3 min relaxation (lying down or seated)"
    ]


def build_body_part_yoga_response(raw_query, focus_term):
    topic = _topic_for_wikipedia_from_focus(focus_term) or (focus_term or raw_query)
    wiki = fetch_wikipedia_summary(topic)
    if not wiki.get("success"):
        gem = fetch_gemini_summary(topic)
        if gem:
            wiki = gem

    poses = _dynamic_yoga_routine_for_focus(focus_term)
    solution = "<ul class='compact-list'>" + "".join([f"<li>{p}</li>" for p in poses]) + "</ul>"
    usage = (
        "Do 5–10 minutes once or twice daily. Move slowly, stay in a pain-free range, and stop if you feel sharp pain, "
        "numbness/tingling, dizziness, or worsening symptoms."
    )
    tips = (
        "If pain is severe, after an injury, or has weakness/numbness, consult a clinician. "
        "For desk work: posture breaks every 30–45 minutes and gentle shoulder retraction can help (general advice)."
    )

    return build_structured_response(
        title=f"Yoga for {focus_term.title() if focus_term else 'your concern'}",
        summary=wiki.get("definition", "Based on general knowledge."),
        details=f"{wiki.get('causes','')}<br>{wiki.get('symptoms','')}",
        solution=solution,
        usage=usage,
        tips=tips
    )


def _parse_gender(text):
    t = normalize(text)
    if any(x in t for x in ["male", "man", "m"]):
        return "Male"
    if any(x in t for x in ["female", "woman", "f"]):
        return "Female"
    if any(x in t for x in ["other", "non-binary", "nb"]):
        return "Other"
    return None


def _parse_body_type_and_dosha(text):
    """
    Accept:
    - Vata/Pitta/Kapha OR
    - skinny/normal/heavy
    Returns (body_type_normalized, dosha)
    """
    t = normalize(text)
    body_type = text.strip() if text else None
    dosha = None
    if "vata" in t or "skinny" in t or "thin" in t or "dry" in t or "restless" in t:
        dosha = "Vata"
    elif "pitta" in t or "hot" in t or "angry" in t or "burning" in t or "sharp" in t:
        dosha = "Pitta"
    elif "kapha" in t or "heavy" in t or "slow" in t or "mucus" in t or "calm" in t:
        dosha = "Kapha"
    elif "normal" in t:
        dosha = "Pitta"
    return body_type, dosha


def _parse_experience_level(text):
    t = normalize(text)
    if any(x in t for x in ["beginner", "new", "start", "starter"]):
        return "beginner"
    if any(x in t for x in ["advanced", "expert", "pro"]):
        return "advanced"
    if any(x in t for x in ["intermediate", "medium", "regular"]):
        return "intermediate"
    return None


def _parse_minutes_per_day(text):
    t = normalize(text)
    minute_match = re.search(r"\b(\d{1,3})\s*(min|mins|minute|minutes)\b", t)
    if minute_match:
        return int(minute_match.group(1))
    hour_match = re.search(r"\b(\d{1,2})\s*(hour|hours|hr|hrs)\b", t)
    if hour_match:
        return int(hour_match.group(1)) * 60
    return None


def _parse_days(text):
    t = normalize(text)
    day_match = re.search(r"\b(\d{1,2})\s*(day|days)\b", t)
    if day_match:
        return int(day_match.group(1))
    if "week" in t or "7-day" in t or "7 day" in t:
        return 7
    return None


def generate_daywise_plan(inputs, requested_types):
    """
    Generate a simple personalized day-wise plan for only the requested types.
    requested_types: subset of {"diet","workout","yoga"}
    """
    goal = inputs.get("goal") or "stamina"
    days = inputs.get("days") or 7
    minutes = inputs.get("minutes_per_day") or 30
    dosha = inputs.get("dosha")  # may be None
    health_conditions = (inputs.get("health_conditions") or "").lower()
    diet_preference = (inputs.get("diet_preference") or "").lower()
    experience_level = inputs.get("experience_level") or "beginner"

    def adjust_workout_line(line):
        l = line
        low_intensity = experience_level == "beginner"
        if any(x in health_conditions for x in ["bp", "hypertension", "high bp"]):
            if "HIIT" in l or "Interval" in l:
                return f"Day session: Brisk walk + mobility (BP-friendly) ({minutes} min)"
        if any(x in health_conditions for x in ["knee", "injury", "back", "sprain"]):
            if "HIIT" in l or "Interval" in l:
                return f"Day session: Low-impact cardio + mobility ({minutes} min)"
        if low_intensity:
            if "HIIT" in l or "compound" in l.lower() or "hypertrophy" in l.lower():
                return f"Day session: Light strength + core + mobility ({minutes} min)"
        return l

    # Diet preference note appended to each day line
    if "non-veg" in diet_preference or "non veg" in diet_preference or "meat" in diet_preference:
        diet_pref_note = "Choose lean proteins; avoid deep-fried/spicy overload."
    elif "egg" in diet_preference:
        diet_pref_note = "Include eggs as lean protein; keep preparations simple."
    else:
        diet_pref_note = "Use dals/legumes for protein; avoid heavy oily desserts."

    solution_parts = []
    if "workout" in requested_types:
        workout_days = build_daywise_workout(goal, days, minutes)
        workout_days_adj = []
        for item in workout_days:
            if "Day " in item:
                # item already has minutes; adjust only the session part
                adjusted = item
                # Simple replacements based on conditions/experience
                if any(x in health_conditions for x in ["bp", "hypertension", "high bp"]) and ("HIIT" in item or "Interval" in item):
                    adjusted = item.replace("HIIT intervals + core", "Brisk walk + mobility (BP-friendly)").replace("Interval run/cycle + core", "Brisk walk + mobility (BP-friendly)")
                if any(x in health_conditions for x in ["knee", "injury", "back", "sprain"]) and ("HIIT" in item or "Interval" in item):
                    adjusted = item.replace("HIIT intervals + core", "Low-impact cardio + mobility").replace("Interval run/cycle + core", "Low-impact cardio + mobility")
                if experience_level == "beginner" and ("HIIT" in item or "compound" in item.lower() or "hypertrophy" in item.lower()):
                    adjusted = re.sub(r"\(.*?\)\s*$", "", item).split(": ", 1)[-1]
                    adjusted = f"Day {len(workout_days_adj)+1}: Light strength + core + mobility ({minutes} min)"
                workout_days_adj.append(adjusted)
            else:
                workout_days_adj.append(adjust_workout_line(item))
        solution_parts.append(
            f"<div><b>🏋️ Workout Plan</b><ul class='compact-list'>{''.join([f'<li>{d}</li>' for d in workout_days_adj])}</ul></div>"
        )

    if "yoga" in requested_types:
        yoga_days, yoga_overlay = build_daywise_yoga(goal, days, minutes, dosha)
        # Add safety note if injuries/backs mentioned (keep it generic)
        extra_yoga_tip = ""
        if any(x in health_conditions for x in ["knee", "injury", "back", "sprain"]):
            extra_yoga_tip = " For injuries/back, keep poses gentle and use supports if needed."
        yoga_html = "".join([f"<li>{d}</li>" for d in yoga_days])
        solution_parts.append(
            f"<div><b>🧘 Yoga Plan</b><ul class='compact-list'>{yoga_html}</ul><div class='hint-box'>Dosha note: {yoga_overlay}{extra_yoga_tip}</div></div>"
        )

    if "diet" in requested_types:
        diet_days, dosha_hint = build_daywise_diet(goal, days, dosha)
        diet_html_days = []
        for d in diet_days:
            diet_html_days.append(f"{d}<br><span style='font-size:0.88rem'>{diet_pref_note}</span>")
        diet_html = "".join([f"<li>{d}</li>" for d in diet_html_days])
        solution_parts.append(
            f"<div><b>🥗 Diet Plan</b><ul class='compact-list'>{diet_html}</ul><div class='hint-box'>Dosha diet note: {dosha_hint}</div></div>"
        )

    details = (
        f"Age: {inputs.get('age') or 'N/A'} | Gender: {inputs.get('gender') or 'N/A'} | "
        f"Body type: {inputs.get('body_type') or 'N/A'} | Dosha: {dosha or 'N/A'}<br>"
        f"Goal: {goal.title()} | Conditions: {(inputs.get('health_conditions') or 'None specified')}"
    )

    usage = (
        f"Follow Day 1 → Day {days}. If you feel pain, dizziness, or symptoms worsen, stop and seek medical advice. "
        f"Keep sessions within {minutes} minutes/day and maintain hydration."
    )

    tips = f"Experience level: {experience_level}. {('Diet preference: ' + (inputs.get('diet_preference') or 'N/A'))}"

    title = None
    if requested_types == {"diet"}:
        title = "Personalized Diet Plan"
    elif requested_types == {"workout"}:
        title = "Personalized Workout Plan"
    elif requested_types == {"yoga"}:
        title = "Personalized Yoga Plan"
    else:
        title = "Personalized Plan"

    return build_structured_response(
        title=title,
        summary=f"Personalized {title} for {days} days ({minutes} minutes/day).",
        details=details,
        solution="".join(solution_parts) if solution_parts else "",
        usage=usage,
        tips=tips
    )


def handle_planner_flow(state, msg, requested_types):
    """
    Interactive step-by-step planner suitability questions.
    Does NOT generate a plan until all required inputs are collected.
    """
    pm = state["planner_mode"]
    inputs = pm.get("inputs", {})
    step = pm.get("step", 0)

    q_order = [
        "age",
        "gender",
        "body_type",
        "health_conditions",
        "goal",
        "diet_preference",
        "experience_level",
        "minutes_per_day",
        "days"
    ]
    current_key = q_order[step] if step < len(q_order) else None
    t = normalize(msg)

    def ask_question(next_step):
        pm["step"] = next_step
        q = q_order[next_step]
        if q == "age":
            question = "Q1: How old are you? (in years)"
        elif q == "gender":
            question = "Q2: Gender (male/female/other). You can say 'prefer not to say'."
        elif q == "body_type":
            question = "Q3: Body type: Vata/Pitta/Kapha OR skinny/normal/heavy"
        elif q == "health_conditions":
            question = "Q4: Any health conditions/injuries? (e.g., BP, diabetes, knee pain)"
        elif q == "goal":
            question = "Q5: Goal (weight loss / muscle gain / stamina / flexibility)"
        elif q == "diet_preference":
            question = "Q6: Diet preference (veg / non-veg / eggetarian)"
        elif q == "experience_level":
            question = "Q7: Experience level (beginner / intermediate / advanced)"
        elif q == "minutes_per_day":
            question = "Q8: Available time per day (e.g., 30 minutes or 1 hour)"
        else:
            question = "Q9: Number of days for the plan (e.g., 7 or 14)"
        html = build_structured_response(
            title="Plan setup",
            summary=question,
            details="Answer in a single line. I will use it to personalize safely.",
            solution="",
            usage="",
            tips="You can also type short forms like: '25', 'male', 'skinny', 'diabetes', 'weight loss', 'veg', 'beginner', '30 min', '7 days'."
        )
        return {"html": html, "speech": question}

    if current_key == "age":
        age_match = re.search(r"\b(\d{2,3})\b", t)
        if age_match:
            inputs["age"] = int(age_match.group(1))
            inputs["body_type"] = inputs.get("body_type")  # keep
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q1: Age", "Please enter your age in years (e.g., 25).", "", "", ""), "speech": "Please enter your age in years."}

    if current_key == "gender":
        g = _parse_gender(msg) if t else None
        if g:
            inputs["gender"] = g
            return ask_question(step + 1)
        if any(x in t for x in ["prefer not", "n/a", "na", "skip", "unknown"]):
            inputs["gender"] = "Prefer not to say"
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q2: Gender", "Please say male/female/other (or 'prefer not to say').", "", "", ""), "speech": "Please say your gender or prefer not to say."}

    if current_key == "body_type":
        body_type, dosha = _parse_body_type_and_dosha(msg)
        if dosha:
            inputs["body_type"] = body_type
            inputs["dosha"] = dosha
            state["last_body_type"] = body_type
            state["dosha"] = dosha
            return ask_question(step + 1)
        # Try direct dosha words
        if any(x in t for x in ["vata", "pitta", "kapha"]):
            # fallback if mapping failed
            inputs["dosha"] = "Vata" if "vata" in t else ("Pitta" if "pitta" in t else "Kapha")
            inputs["body_type"] = msg
            state["last_body_type"] = msg
            state["dosha"] = inputs["dosha"]
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q3: Body type", "Please answer with Vata/Pitta/Kapha or skinny/normal/heavy.", "", "", ""), "speech": "Please answer with Vata or Pitta or Kapha, or skinny/normal/heavy."}

    if current_key == "health_conditions":
        # Store raw text; later generate plan adjusts safely.
        inputs["health_conditions"] = msg.strip()
        # Optional: detect last disease
        disease_key = find_medical_match(t)
        if disease_key:
            state["last_disease"] = disease_key
        return ask_question(step + 1)

    if current_key == "goal":
        goal = parse_goal_from_text(msg)
        if not goal:
            # allow direct user choices
            if "weight loss" in t or "lose weight" in t or "slim" in t:
                goal = "weight loss"
            elif "muscle gain" in t or "gain muscle" in t or "strength" in t:
                goal = "muscle gain"
            elif "stamina" in t or "endurance" in t:
                goal = "stamina"
            elif "flexibility" in t or "mobility" in t or "stretch" in t:
                goal = "flexibility"
        if goal:
            inputs["goal"] = goal
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q5: Goal", "Please choose: weight loss / muscle gain / stamina / flexibility.", "", "", ""), "speech": "Please choose your goal."}

    if current_key == "diet_preference":
        if "veg" in t or "vegetarian" in t:
            inputs["diet_preference"] = "veg"
            return ask_question(step + 1)
        if "non-veg" in t or "non veg" in t or "nonveg" in t or "meat" in t:
            inputs["diet_preference"] = "non-veg"
            return ask_question(step + 1)
        if "egg" in t:
            inputs["diet_preference"] = "eggetarian"
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q6: Diet preference", "Please say veg / non-veg / eggetarian.", "", "", ""), "speech": "Please tell diet preference: veg, non-veg, or eggetarian."}

    if current_key == "experience_level":
        exp = _parse_experience_level(msg)
        if exp:
            inputs["experience_level"] = exp
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q7: Experience level", "Please say beginner / intermediate / advanced.", "", "", ""), "speech": "Please tell your experience level."}

    if current_key == "minutes_per_day":
        mins = _parse_minutes_per_day(msg)
        if mins and mins >= 10:
            inputs["minutes_per_day"] = mins
            return ask_question(step + 1)
        return {"html": build_structured_response("Plan setup", "Q8: Time per day", "Please enter minutes per day (e.g., 30 minutes or 1 hour).", "", "", ""), "speech": "Please enter your minutes per day."}

    if current_key == "days":
        d = _parse_days(msg)
        if d and d >= 1:
            inputs["days"] = max(1, min(30, d))
            # finalize
            pm["active"] = False
            pm["step"] = 0
            pm["requested_types"] = requested_types
            state["dosha"] = inputs.get("dosha")
            # Store last_plan_type for follow-ups
            if len(requested_types) == 1:
                state["last_plan_type"] = next(iter(requested_types))
            plan_html = generate_daywise_plan(inputs, requested_types)
            return {
                "html": plan_html,
                "speech": f"Your plan is ready for {inputs.get('days')} days. Start with Day 1."
            }

    # If parsing fails
    return {"html": build_structured_response("Plan setup", "Clarification needed", "Please answer the current question again.", "", "", ""), "speech": "Please answer the question again."}


def trainer_response(state, msg):
    tstate = state["trainer_mode"]
    tstate["active"] = True

    parsed_goal = parse_goal_from_text(msg)
    parsed_days, parsed_minutes = parse_days_and_minutes(msg)
    parsed_components = parse_components(msg)

    if parsed_goal:
        tstate["goal"] = parsed_goal
    if parsed_days:
        tstate["days"] = parsed_days
    if parsed_minutes:
        tstate["minutes"] = parsed_minutes
    if parsed_components:
        tstate["components"] = parsed_components

    if not tstate["goal"]:
        return {
            "html": (
                "🏋️ <b>Personal Trainer Mode enabled.</b><br>"
                "Please share your goal in your own words (examples: <b>weight gain</b>, <b>fat loss</b>, "
                "<b>tone body</b>, <b>strength</b>, <b>stamina</b>, <b>flexibility</b>)."
            ),
            "speech": "Please share your fitness goal."
        }

    if not tstate["days"]:
        return {
            "html": f"✅ Goal set to <b>{tstate['goal'].title()}</b>.<br>Now tell me for how many days you want the plan (for example: 7 days or 14 days).",
            "speech": "Please tell me plan duration in days."
        }

    if not tstate["minutes"]:
        return {
            "html": f"✅ Duration set to <b>{tstate['days']} days</b>.<br>Now tell me how much time per day you can give (for example: 30 minutes or 1 hour).",
            "speech": "Please tell me how much time per day you can give."
        }

    days = max(1, min(30, int(tstate["days"])))
    minutes = max(15, min(180, int(tstate["minutes"])))
    goal = tstate["goal"]
    components = tstate["components"]
    dosha = state.get("dosha")

    sections = []
    combo_lines = []
    if "workout" in components:
        workout_days = build_daywise_workout(goal, days, minutes)
        sections.append(("Workout plan (separate)", "<ul class='compact-list'>" + format_list(workout_days) + "</ul>"))
        combo_lines.append("Workout")
    if "yoga" in components:
        yoga_days, yoga_overlay = build_daywise_yoga(goal, days, minutes, dosha)
        sections.append((
            "Yoga plan (separate)",
            "<ul class='compact-list'>" + format_list(yoga_days) + "</ul>"
            f"<div class='safe-box'>Dosha yoga note: {yoga_overlay}</div>"
        ))
        combo_lines.append("Yoga")
    if "diet" in components:
        diet_days, dosha_hint = build_daywise_diet(goal, days, dosha)
        sections.append((
            "Diet plan (separate)",
            "<ul class='compact-list'>" + format_list(diet_days) + "</ul>"
            f"<div class='safe-box'>Dosha diet note: {dosha_hint}</div>"
        ))
        combo_lines.append("Diet")

    if len(combo_lines) > 1:
        sections.append((
            "Combined daily routine",
            f"For each of the next <b>{days} days</b>: do your selected "
            f"<b>{', '.join(combo_lines)}</b> plan within <b>{minutes} minutes/day</b> split into blocks "
            "(example: 50% workout, 30% yoga, 20% meal planning/meal discipline)."
        ))

    wiki_links = (
        "<a href='https://en.wikipedia.org/wiki/Physical_fitness' target='_blank'>Fitness basics</a> | "
        "<a href='https://en.wikipedia.org/wiki/Yoga' target='_blank'>Yoga</a> | "
        "<a href='https://en.wikipedia.org/wiki/Healthy_diet' target='_blank'>Healthy diet</a>"
    )
    sections.append(("Reference links", wiki_links))
    sections.append(("Progress tracking", "Track stamina, sleep, mood, resting heart rate, and session completion every 3 days."))

    response = build_response_card(
        f"Trainer Plan: {goal.title()} ({days} days, {minutes} min/day)",
        sections,
        hint="Reply with changes like: 'only workout', 'add yoga', '14 days', '45 minutes', or 'trainer reset'."
    )
    return {"html": f"{response}<br>{SAFETY_DISCLAIMER}", "speech": f"Here is your detailed {goal} plan."}


def persist_chat(user_id, message, response, dosha):
    SF_CLIENT.save_chat(user_id=user_id, message=message, response=response, dosha=dosha)


def format_list(items):
    return "".join(f"<li>{item}</li>" for item in items)


def build_response_card(title, sections, hint=None):
    # Keep backward compatibility with existing calls (title + list of (label, html_content)).
    # Map the first few sections into the strict structured-card slots.
    summary = sections[0][1] if len(sections) > 0 else ""
    details = sections[1][1] if len(sections) > 1 else ""
    solution = ""
    if len(sections) > 2:
        solution = "".join(c for _, c in sections[2:])
    elif len(sections) == 2:
        solution = sections[1][1]
    else:
        solution = summary

    usage = hint or ""
    tips = ""
    if len(sections) > 3 and not usage:
        usage = sections[3][1]
    if len(sections) > 4:
        tips = "".join(c for _, c in sections[4:])

    return build_structured_response(
        title=title,
        summary=summary,
        details=details,
        solution=solution,
        usage=usage,
        tips=tips
    )


def general_chat_response(msg, state):
    if any(w in msg for w in {"thanks", "thank you", "thx"}):
        return build_response_card(
            "You're welcome.",
            [
                ("What I can answer", "<ul class='compact-list'>" + format_list([
                    "General symptoms and likely Ayurvedic home-care support",
                    "Remedies from the dataset",
                    "Dosha-wise diet, yoga, and routine guidance"
                ]) + "</ul>")
            ],
            hint="Try: 'I have eye irritation', 'diet for acidity', or 'exercise for weight loss'."
        )
    if "how are you" in msg:
        return build_response_card(
            "I am ready to help.",
            [("Ask in plain language", "Describe your symptom or goal, and I will map it to remedies, diet, yoga, and routine.")],
            hint="Example: 'I have bloating after meals. What should I do?'"
        )
    if "who are you" in msg:
        return build_response_card(
            "About Dr. Herbal",
            [("Role", "I am your local Ayurvedic chatbot for symptom guidance, dosha balance, and lifestyle planning.")],
            hint="I do not replace emergency or specialist medical care."
        )
    if "help" in msg:
        return build_response_card(
            "How to ask better questions",
            [
                ("Symptom query", "Example: 'I have eye irritation and burning'."),
                ("Diet query", "Example: 'What should I eat for acidity?'"),
                ("Fitness query", "Example: 'I want weight loss with yoga + workout plan'.")
            ],
            hint="You can ask in Hindi-English too: 'pet kharab', 'sar dard', 'aankh jalan'."
        )
    if state.get("dosha"):
        return build_response_card(
            f"{state['dosha']} profile active",
            [("Personalized mode", "I will prioritize dosha-compatible diet, yoga, and routine in every answer.")],
            hint="Describe your issue directly, e.g., 'I have acidity and poor sleep'."
        )
    return build_response_card(
        "General health questions are supported",
        [("What to do", "Describe your symptom naturally, and I will map it to guidance and practical next steps.")],
        hint="Example: 'I have eyes irritation problem. What should I do?'"
    )
def build_structured_response(title, summary, details, solution, usage, tips):
    return f"""
<div class='response-card'>
  <b>🧾 Topic:</b> {title}

  <span class='section-title'>📖 Explanation:</span>
  {summary}

  <span class='section-title'>⚠️ Causes / Details:</span>
  {details}

  <span class='section-title'>🌿 Solution / Remedy:</span>
  {solution}

  <span class='section-title'>📝 How to Use:</span>
  {usage}

  <span class='section-title'>💡 Tips:</span>
  {tips}
</div>
"""
@app.route("/")
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route("/chat", methods=["POST"])
def chat():
    raw_msg = request.form.get("msg", "").strip()
    if not raw_msg:
        html = build_structured_response(
            "Dr. Herbal",
            "Type a message to get started.",
            "",
            "",
            "Example: `remedy for cough` or `diet plan`",
            "Educational guidance only; not a diagnosis."
        )
        html = html + "<br>" + SAFETY_DISCLAIMER
        return {"html": html, "speech": "Type a message to get started.", "dosha": None}

    user_id = _get_current_user_id() or "anonymous"
    state = CONTEXT_STORE[user_id]
    # Resolve short follow-ups using context memory before routing.
    resolved_raw_msg = resolve_followup_message(raw_msg, state)
    msg = normalize(resolved_raw_msg)
    intent_guess, intent_conf = detect_intent_with_confidence(msg)

    # Store user message (last 5–10 messages per user)
    state["chat_history"].append({"role": "user", "text": msg})
    state["chat_history"] = state["chat_history"][-10:]
    previous_context = " ".join([m["text"] for m in state["chat_history"]])

    incoming_dosha = request.form.get("dosha", None)
    if incoming_dosha in ("Vata", "Pitta", "Kapha"):
        state["dosha"] = incoming_dosha

    def html_to_speech(h):
        # JS already strips tags, but keep speech clean server-side too.
        return re.sub(r"<[^>]*>", " ", h).replace("&nbsp;", " ").strip()

    # Always refresh memory signals (lightweight)
    enhance_context_detection(state, resolved_raw_msg, intent_guess=intent_guess)

    # --------------------
    # Session-based auth
    # --------------------
    if msg.startswith("register "):
        res = _handle_register(raw_msg, state)
        speech = res.get("speech", "Registered.")
        state["chat_history"].append({"role": "bot", "text": speech})
        html = res["html"] + "<br>" + SAFETY_DISCLAIMER
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}
    if msg.startswith("login "):
        res = _handle_login(raw_msg, state)
        speech = res.get("speech", "Logged in.")
        state["chat_history"].append({"role": "bot", "text": speech})
        html = res["html"] + "<br>" + SAFETY_DISCLAIMER
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}
    if msg == "logout":
        res = _handle_logout(state)
        speech = res.get("speech", "Logged out.")
        state["chat_history"].append({"role": "bot", "text": speech})
        html = res["html"] + "<br>" + SAFETY_DISCLAIMER
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Legacy dosha questionnaire (kept to avoid breaking features)
    # --------------------
    if state.get("questionnaire", {}).get("active"):
        qres = process_questionnaire_answer(state, msg)
        persist_chat(user_id, raw_msg, qres["html"], state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": qres.get("speech", "")})
        return {"html": qres["html"], "speech": qres.get("speech", ""), "dosha": state.get("dosha")}

    if msg == "trainer reset":
        state["trainer_mode"] = {
            "active": False,
            "goal": None,
            "days": None,
            "minutes": None,
            "components": {"workout", "diet", "yoga"}
        }
        state["questionnaire"]["active"] = False
        state["planner_mode"]["active"] = False
        state["planner_mode"]["step"] = 0
        state["planner_mode"]["requested_types"] = set()
        html = build_structured_response(
            "Trainer reset",
            "Trainer and planner flows have been reset.",
            "",
            "Ask: `trainer mode`, or `diet plan` / `workout plan` / `yoga plan`.",
            "Type your request in plain words.",
            "Safety first: stop if symptoms worsen."
        ) + "<br>" + SAFETY_DISCLAIMER
        persist_chat(user_id, raw_msg, html, state.get("dosha"))
        return {"html": html, "speech": "Trainer reset.", "dosha": state.get("dosha")}

    # --------------------
    # Planner flow
    # --------------------
    def detect_requested_plan_types(t):
        # Strict explicit filters
        if "only yoga" in t:
            return {"yoga"}
        if "only diet" in t:
            return {"diet"}
        if "only workout" in t or "only exercise" in t:
            return {"workout"}

        # Direct plan requests
        types = set()
        if "diet plan" in t or (("what about" in t or "and") and "diet" in t):
            types.add("diet")
        if "workout plan" in t or "exercise plan" in t or "workout plan" in t:
            types.add("workout")
        if "yoga plan" in t:
            types.add("yoga")

        # Also allow follow-up phrasing
        if "what about diet" in t:
            types = {"diet"}
        if "and diet" in t and "diet plan" not in t and not types:
            types = {"diet"}
        if "what about workout" in t or "and workout" in t:
            types = {"workout"} if "workout" in t else types
        if "what about yoga" in t or "and yoga" in t:
            types = {"yoga"} if "yoga" in t else types
        return types or None

    def planner_inputs_complete(inputs):
        required = ["age", "body_type", "health_conditions", "goal", "diet_preference", "experience_level", "minutes_per_day", "days"]
        return all(inputs.get(k) is not None for k in required)

    def planner_next_step(inputs):
        # Step order must match handle_planner_flow's q_order.
        if inputs.get("age") is None:
            return 0
        if inputs.get("gender") is None:
            return 1
        if inputs.get("body_type") is None:
            return 2
        if inputs.get("health_conditions") is None:
            return 3
        if inputs.get("goal") is None:
            return 4
        if inputs.get("diet_preference") is None:
            return 5
        if inputs.get("experience_level") is None:
            return 6
        if inputs.get("minutes_per_day") is None:
            return 7
        if inputs.get("days") is None:
            return 8
        return 8

    requested_types = detect_requested_plan_types(msg)

    if state["planner_mode"]["active"]:
        # Continue the current suitability flow.
        rtypes = state["planner_mode"].get("requested_types") or requested_types or {"diet", "workout", "yoga"}
        plan_res = handle_planner_flow(state, raw_msg, rtypes)
        html = plan_res["html"] + "<br>" + SAFETY_DISCLAIMER
        state["chat_history"].append({"role": "bot", "text": plan_res.get("speech", "")})
        persist_chat(user_id, raw_msg, plan_res["html"], state.get("dosha"))
        return {"html": html, "speech": plan_res.get("speech", ""), "dosha": state.get("dosha")}

    if requested_types:
        pm = state["planner_mode"]
        # Resume if inputs are complete, otherwise ask suitability questions.
        if planner_inputs_complete(pm.get("inputs", {})) and pm.get("active") is False:
            plan_html = generate_daywise_plan(pm["inputs"], requested_types)
            plan_res = {"html": plan_html, "speech": f"Your plan is ready for {pm['inputs'].get('days')} days."}
            state["last_plan_type"] = next(iter(requested_types)) if len(requested_types) == 1 else None
        else:
            pm["active"] = True
            pm["requested_types"] = requested_types
            pm["step"] = planner_next_step(pm.get("inputs", {}))
            plan_res = handle_planner_flow(state, raw_msg, requested_types)

        html = plan_res["html"] + "<br>" + SAFETY_DISCLAIMER
        persist_chat(user_id, raw_msg, plan_res["html"], state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": plan_res.get("speech", "")})
        return {"html": html, "speech": plan_res.get("speech", ""), "dosha": state.get("dosha")}

    # --------------------
    # Continue active legacy trainer flow
    # --------------------
    if state.get("trainer_mode", {}).get("active"):
        tres = trainer_response(state, msg)
        speech = tres.get("speech", "Trainer mode response.")
        state["chat_history"].append({"role": "bot", "text": speech})
        persist_chat(user_id, raw_msg, tres["html"], state.get("dosha"))
        return {"html": tres["html"], "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Legacy trainer mode (kept for backward compatibility)
    # --------------------
    if any(word in msg for word in TRAINER_WORDS):
        tres = trainer_response(state, msg)
        # trainer_response already appends SAFETY_DISCLAIMER
        speech = tres.get("speech", "Trainer mode response.")
        state["chat_history"].append({"role": "bot", "text": speech})
        persist_chat(user_id, raw_msg, tres["html"], state.get("dosha"))
        return {"html": tres["html"], "speech": speech, "dosha": state.get("dosha")}

    # Dosha detection profile (kept to avoid breaking old behavior)
    detected_dosha = get_dosha_score(msg)
    if detected_dosha and not state.get("planner_mode", {}).get("active"):
        state["dosha"] = detected_dosha
        info = ANALYSIS_DB[detected_dosha]
        html = build_structured_response(
            title=f"{detected_dosha} profile",
            summary=info["desc"],
            details="Avoid foods that aggravate your dosha and choose supportive habits.",
            solution=f"Avoid: {', '.join(info['bad']) if isinstance(info['bad'], (list, tuple)) else info['bad']}<br>Favor: {', '.join(info['good']) if isinstance(info['good'], (list, tuple)) else info['good']}",
            usage=f"Yoga support: {DOSHA_YOGA_PLAN.get(detected_dosha, '')}",
            tips="Tell me your goal or symptom (e.g., 'diet plan', 'remedy for migraine')."
        ) + "<br>" + SAFETY_DISCLAIMER
        speech = f"You seem to be {detected_dosha}. {info['desc']}"
        persist_chat(user_id, raw_msg, html, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Greetings / casual chat
    # --------------------
    if any(g in msg for g in GREETING_WORDS) or msg in {"hi", "hey"}:
        html = (
            "<b>Namaste! 🙏</b><br>"
            "I can help with remedies, diet/workout/yoga plans, and health information.<br>"
            "Try: <b>remedy for migraine</b> or <b>diet plan</b>."
        )
        speech = "Namaste. Tell me your symptom or type diet plan/workout plan/yoga plan."
        persist_chat(user_id, raw_msg, html, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    if is_casual_or_compliment_message(raw_msg):
        html = "Thank you! 😊<br>I am here to help. You can ask me about remedies, diet, workout, or yoga plans."
        speech = "Thank you. You can ask your next health question anytime."
        persist_chat(user_id, raw_msg, html, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    if any(w in msg for w in {"thanks", "thank you", "thx"}):
        html = "You're welcome! 🙏<br>Would you like a diet, workout, yoga, or remedy suggestion next?"
        speech = "You're welcome. What would you like next?"
        persist_chat(user_id, raw_msg, html, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Body-part yoga Q&A (avoid wrong Wikipedia matches like Yoga Nidra)
    # --------------------
    if _is_body_part_yoga_question(raw_msg):
        focus = _extract_focus_term(raw_msg) or raw_msg
        card = build_body_part_yoga_response(raw_msg, focus)
        html = card + "<br>" + SAFETY_DISCLAIMER
        speech = "Here are gentle yoga suggestions."
        persist_chat(user_id, raw_msg, card, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Herb + condition suitability Q&A (e.g., "can I eat ginger if I have migraine?")
    # --------------------
    mentioned_herb = extract_mentioned_herb(raw_msg)
    linked_disease = find_medical_match(msg) or state.get("last_disease")
    suitability_question = any(x in msg for x in ["can i", "is it okay", "should i", "can we", "can i eat", "can i take", "safe"])
    if mentioned_herb and linked_disease and suitability_question:
        herb_data = HERB_REACTION_DB.get(mentioned_herb, {})
        category, plant, usage = MEDICAL_DB.get(linked_disease, ["General", "N/A", "Consult practitioner."])
        state["last_disease"] = linked_disease
        current_dosha = state.get("dosha")
        caution = check_herb_reaction(mentioned_herb, current_dosha) if current_dosha else ""

        safe_note = "Based on general knowledge, it may be used in moderate amounts if tolerated."
        if current_dosha and current_dosha in herb_data.get("bad_for", []):
            safe_note = f"Use caution: this herb may aggravate {current_dosha} in some people."

        html_card = build_structured_response(
            title=f"{mentioned_herb.title()} for {linked_disease.title()}",
            summary=safe_note,
            details=f"Condition: {linked_disease.title()} ({category})<br>Herb nature: {herb_data.get('energy', 'N/A')}",
            solution=f"Relevant remedy in dataset: {plant}<br>{caution}",
            usage=f"Use small, food-level quantities first and monitor symptoms. Related usage: {usage}",
            tips="If symptoms worsen, or if you have chronic disease/pregnancy/regular medication, consult a qualified clinician."
        )
        html = html_card + "<br>" + SAFETY_DISCLAIMER
        speech = f"For {linked_disease}, {mentioned_herb} may be used carefully based on tolerance."
        persist_chat(user_id, raw_msg, html_card, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Herb queries (local DB)
    # --------------------
    for herb, data in HERB_REACTION_DB.items():
        if herb in msg:
            dosha = state.get("dosha") or get_dosha_score(msg)
            state["dosha"] = dosha or state.get("dosha")
            reaction_html = check_herb_reaction(herb, state.get("dosha"))
            html = build_structured_response(
                title=f"Herb: {herb.title()}",
                summary=f"Energy: {data['energy']}. Useful as educational guidance.",
                details=f"Good for: {', '.join(data['good_for']) if data['good_for'] else 'N/A'}<br>Caution for: {', '.join(data['bad_for']) if data['bad_for'] else 'No major caution listed'}.",
                solution=f"Practical tip: {data['tip']}<br>{reaction_html}",
                usage="Use traditionally in safe amounts and verify with a qualified practitioner.",
                tips=f"If you have chronic disease, pregnancy, or severe symptoms, seek medical care."
            ) + "<br>" + SAFETY_DISCLAIMER
            speech = f"{herb.title()} energy is {data['energy']}. {data['tip']}"
            persist_chat(user_id, raw_msg, html, state.get("dosha"))
            state["chat_history"].append({"role": "bot", "text": speech})
            return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    herb_row = find_herb_info_match(msg)
    if herb_row:
        html = build_structured_response(
            title=f"{herb_row.get('Common Name', 'Herb')} ({herb_row.get('Latin Name', 'N/A')})",
            summary="Commonly used in Ayurveda (educational dataset).",
            details=f"Main action: {herb_row.get('Main Action', 'N/A')}<br>Therapeutic uses: {herb_row.get('Therapeutic Uses', 'N/A')}",
            solution=f"Potency: {herb_row.get('Potency', 'N/A')} | Taste: {herb_row.get('Taste', 'N/A')}",
            usage="Follow traditional guidance and consult a practitioner for suitability.",
            tips="Avoid self-treatment for severe or persistent symptoms."
        ) + "<br>" + SAFETY_DISCLAIMER
        speech = f"{herb_row.get('Common Name', 'This herb')} is commonly used in Ayurveda."
        persist_chat(user_id, raw_msg, html, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Intent-based responses
    # --------------------
    # Planless remedies / disease info / Wikipedia knowledge
    disease_key = find_medical_match(msg) or find_medical_match(previous_context) or state.get("last_disease")

    wants_wikipedia = (
        any(x in msg for x in ["what is", "definition of", "define ", "symptoms of", "causes of", "symptoms", "causes"])
        or intent_guess in {"disease_info", "general"}
    )
    wants_remedy = (
        any(x in msg for x in ["remedy", "treatment", "cure", "what to take", "home remedy", "medicine", "herb for"])
        or intent_guess == "remedy"
    )

    # Also support "diet plan" follow-ups without the exact phrase
    if wants_remedy and disease_key:
        state["last_intent"] = "remedy"
        state["last_disease"] = disease_key
        dosha = state.get("dosha") or get_dosha_score(msg)
        if dosha:
            state["dosha"] = dosha
        category, plant, usage = MEDICAL_DB[disease_key]
        support = CATEGORY_SUPPORT_PLAN.get(category, CATEGORY_SUPPORT_PLAN["General"])
        dosha_yoga = DOSHA_YOGA_PLAN.get(state.get("dosha"), "Start with gentle breathing and light stretching.")
        reaction_html = check_herb_reaction(plant, state.get("dosha")) or ""
        panchakarma_html = build_panchakarma(state.get("dosha"), disease_key) or ""

        details = f"Category insight: {category}. {support}"
        solution = f"<b>{plant}</b><br>{reaction_html}{panchakarma_html}"
        usage_block = f"{usage}"
        html_card = build_structured_response(
            title=f"Remedy for {disease_key.title()}",
            summary="Based on general Ayurvedic principles: support digestion, balance doshas, and use supportive lifestyle habits.",
            details=details,
            solution=solution,
            usage=usage_block,
            tips=f"Yoga support: {dosha_yoga}"
        )
        html = html_card + "<br>" + SAFETY_DISCLAIMER
        speech = f"For {disease_key}, consider {plant} as educational guidance."
        persist_chat(user_id, raw_msg, html_card, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    if wants_wikipedia or (disease_key and not wants_remedy and any(x in msg for x in ["what", "symptoms", "causes"])):
        state["last_intent"] = "disease_info"
        wiki = fetch_wikipedia_summary(resolved_raw_msg)
        if not wiki.get("success"):
            gem = fetch_gemini_summary(resolved_raw_msg)
            if gem:
                wiki = gem
        summary = wiki.get("definition", "")
        details = f"{wiki.get('causes', '')}<br>{wiki.get('symptoms', '')}"
        solution = wiki.get("key_facts", "")
        usage = "Use this as educational understanding. If symptoms persist, worsen, or are severe, seek medical care."
        tips = "Keep a symptom note (when it happens, severity, triggers) and prioritize sleep/hydration."
        html_card = build_structured_response(
            title=wiki.get("title", raw_msg),
            summary=summary,
            details=details,
            solution=solution,
            usage=usage,
            tips=tips
        )
        html = html_card + "<br>" + SAFETY_DISCLAIMER
        speech = f"Here is general information about {wiki.get('title','this condition')}."
        persist_chat(user_id, raw_msg, html_card, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    # --------------------
    # Fallback structured help
    # --------------------
    state["last_intent"] = "fallback"
    gem = fetch_gemini_summary(resolved_raw_msg)
    if gem:
        html_card = build_structured_response(
            title=gem.get("title", raw_msg),
            summary=gem.get("definition", "Based on general knowledge."),
            details=f"{gem.get('causes','')}<br>{gem.get('symptoms','')}",
            solution=gem.get("key_facts", "Based on general knowledge."),
            usage="Educational guidance only. If severe or worsening, seek medical care.",
            tips="This response is generated from online model knowledge and may not replace clinical advice."
        )
        html = html_card + "<br>" + SAFETY_DISCLAIMER
        speech = f"Here is dynamic information about {gem.get('title', 'your query')}."
        persist_chat(user_id, raw_msg, html_card, state.get("dosha"))
        state["chat_history"].append({"role": "bot", "text": speech})
        return {"html": html, "speech": speech, "dosha": state.get("dosha")}

    low_conf_note = ""
    if intent_conf < 0.45:
        low_conf_note = "I am not fully confident about your intent, so I need a clearer query."
    help_html = build_structured_response(
        title="I need a bit more info",
        summary=low_conf_note or "I couldn't find a direct match for that wording.",
        details=f"Try asking for: `remedy for <condition>`, or `diet plan` / `workout plan` / `yoga plan`.",
        solution=f"Last topic I detected: {state.get('last_disease') or 'None'}",
        usage="Example: `remedy for migraine` or `give only yoga plan`.",
        tips="Safety: this is educational guidance only; not emergency care."
    )
    html = help_html + "<br>" + SAFETY_DISCLAIMER
    speech = "Please rephrase. Try remedy for a condition or diet/workout/yoga plan."
    persist_chat(user_id, raw_msg, help_html, state.get("dosha"))
    state["chat_history"].append({"role": "bot", "text": speech})
    return {"html": html, "speech": speech, "dosha": state.get("dosha")}

if __name__ == "__main__":
    app.run(debug=True)