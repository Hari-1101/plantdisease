# utils/recommender.py

treatment_data = {
    "Apple - Apple scab": {
        "Cause": "Fungus Venturia inaequalis",
        "Treatment": "Apply fungicides like Captan or Myclobutanil during early leaf development. Plant resistant varieties and ensure good air circulation.",
        "Fertilizer": "Espoma Tree-Tone 6-3-2",
        "Medicine": "Bonide Captan Fungicide or Spectracide Immunox (Myclobutanil)"
    },
    "Apple - Black rot": {
        "Cause": "Fungus Botryosphaeria obtusa",
        "Treatment": "Prune and destroy infected limbs. Maintain tree vigor through proper fertilization and watering.",
        "Fertilizer": "Jobe’s Organics Fruit & Citrus Fertilizer 3-5-5",
        "Medicine": "Remove infected wood + Bayer BioAdvanced 3-in-1 (tebuconazole)"
    },
    "Apple - Cedar apple rust": {
        "Cause": "Fungus Gymnosporangium juniperi-virginianae",
        "Treatment": "Apply fungicides during early spring. Remove nearby juniper hosts to break the disease cycle.",
        "Fertilizer": "Down to Earth Fruit Tree Mix 6-2-4",
        "Medicine": "Spectracide Immunox (Myclobutanil)"
    },
    "Apple - healthy": {
        "Cause": "No disease detected.",
        "Treatment": "Maintain regular monitoring and proper orchard management practices.",
        "Fertilizer": "Miracle-Gro Fruit & Citrus Plant Food Spikes",
        "Medicine": "No treatment needed; just regular care."
    },
    "Corn - Cercospora leaf spot Gray leaf spot": {
        "Cause": "Fungus Cercospora zeae-maydis",
        "Treatment": "Use resistant hybrids. Apply foliar fungicides at tasseling if disease pressure is high. Practice crop rotation and residue management.",
        "Fertilizer": "Urea 46-0-0 + Potash side-dress",
        "Medicine": "Headline AMP Fungicide (pyraclostrobin + metconazole)"
    },
    "Corn - Common rust": {
        "Cause": "Fungus Puccinia sorghi",
        "Treatment": "Plant resistant hybrids. Apply fungicides early if conditions favor disease.",
        "Fertilizer": "13-13-13 balanced fertilizer",
        "Medicine": "Quilt Xcel Fungicide (azoxystrobin + propiconazole)"
    },
    "Corn - Northern Leaf Blight": {
        "Cause": "Fungus Exserohilum turcicum",
        "Treatment": "Use resistant varieties. Apply fungicides when disease reaches the third leaf below the ear.",
        "Fertilizer": "Nature’s Lawn Bio-Enhanced 28-0-0",
        "Medicine": "Trivapro Fungicide (solatenol + azoxystrobin + propiconazole)"
    },
    "Corn - healthy": {
        "Cause": "No disease detected.",
        "Treatment": "Continue with standard crop management practices.",
        "Fertilizer": "Osmocote Smart-Release Plant Food 19-6-12",
        "Medicine": "Maintain standard crop rotation and healthy soil."
    },
    "Grape - Black rot": {
        "Cause": "Fungus Guignardia bidwellii",
        "Treatment": "Remove mummified berries and infected canes. Apply protective fungicides during the growing season.",
        "Fertilizer": "Dr. Earth Fruit Tree Fertilizer 5-5-2",
        "Medicine": "Bonide Mancozeb Flowable with Zinc"
    },
    "Grape - Esca (Black Measles)": {
        "Cause": "Fungal complex: Phaeomoniella chlamydospora + Phaeoacremonium aleophilum",
        "Treatment": "Remove and destroy infected wood. Prune during dry conditions.",
        "Fertilizer": "Jobe’s Organics Fruit & Citrus Fertilizer Spikes",
        "Medicine": "No chemical cure; Tebuconazole has some protective effect."
    },
    "Grape - Leaf blight (Isariopsis Leaf Spot)": {
        "Cause": "Fungus Pseudocercospora vitis",
        "Treatment": "Apply fungicides. Ensure good air circulation through canopy management.",
        "Fertilizer": "E.B. Stone Fruit Tree & Vine Food 7-4-2",
        "Medicine": "Rally 40WSP (Myclobutanil) or Mancozeb"
    },
    "Grape - healthy": {
        "Cause": "No disease detected.",
        "Treatment": "Maintain proper vineyard management practices.",
        "Fertilizer": "Miracle-Gro Shake 'n Feed for Fruit & Citrus",
        "Medicine": "General care with canopy management."
    },
    "Potato - Early blight": {
        "Cause": "Fungus Alternaria solani",
        "Treatment": "Apply Mancozeb or Chlorothalonil. Practice crop rotation and remove plant debris.",
        "Fertilizer": "5-10-10 potato fertilizer (e.g., Espoma Garden-Tone)",
        "Medicine": "Daconil Fungicide (Chlorothalonil) or Mancozeb"
    },
    "Potato - Late blight": {
        "Cause": "Oomycete Phytophthora infestans",
        "Treatment": "Use certified seed potatoes. Apply fungicides preventatively.",
        "Fertilizer": "FoxFarm Happy Frog Tomato & Vegetable 5-7-3",
        "Medicine": "Revus (mandipropamid) or Orondis Opti (oxathiapiprolin + chlorothalonil)"
    },
    "Potato - healthy": {
        "Cause": "No disease detected.",
        "Treatment": "Continue with standard crop management practices.",
        "Fertilizer": "Down to Earth Vegetable Garden Fertilizer 4-4-4",
        "Medicine": "Maintain good rotation and sanitation."
    },
    "Tomato - Bacterial spot": {
        "Cause": "Bacterium Xanthomonas campestris pv. vesicatoria",
        "Treatment": "Use disease-free seeds. Apply copper-based bactericides. Practice crop rotation.",
        "Fertilizer": "Espoma Tomato-Tone 3-4-6",
        "Medicine": "Bonide Liquid Copper Fungicide or Kocide 3000 (Copper Hydroxide)"
    },
    "Tomato - Early blight": {
        "Cause": "Fungus Alternaria linariae (formerly A. solani)",
        "Treatment": "Apply chlorothalonil. Remove infected plant debris. Practice crop rotation.",
        "Fertilizer": "Miracle-Gro Performance Organics Edibles 7-6-9",
        "Medicine": "Daconil (Chlorothalonil) or Mancozeb"
    },
    "Tomato - Late blight": {
        "Cause": "Oomycete Phytophthora infestans",
        "Treatment": "Apply fungicides preventatively. Remove and destroy infected plants.",
        "Fertilizer": "FoxFarm Tomato & Vegetable Fertilizer 5-7-3",
        "Medicine": "Orondis Ultra (oxathiapiprolin + mandipropamid)"
    },
    "Tomato - Leaf Mold": {
        "Cause": "Fungus Passalora fulva (formerly Fulvia fulva)",
        "Treatment": "Ensure good air circulation. Apply fungicides. Avoid overhead watering.",
        "Fertilizer": "Neptune’s Harvest Tomato & Veg 2-4-2",
        "Medicine": "Inspire Super (difenoconazole + cyprodinil) or Mancozeb"
    },
    "Tomato - Septoria leaf spot": {
        "Cause": "Fungus Septoria lycopersici",
        "Treatment": "Remove infected leaves. Apply fungicides. Practice crop rotation.",
        "Fertilizer": "Jobe’s Organics Vegetable & Tomato Fertilizer",
        "Medicine": "Daconil or Bonide Mancozeb"
    },
    "Tomato - Spider mites Two-spotted spider mite": {
        "Cause": "Mite Tetranychus urticae",
        "Treatment": "Use miticides or insecticidal soaps. Encourage natural predators.",
        "Fertilizer": "Dr. Earth Organic Tomato & Veg Fertilizer",
        "Medicine": "Bonide Mite-X or Floramite (for severe cases)"
    },
    "Tomato - Target Spot": {
        "Cause": "Fungus Corynespora cassiicola",
        "Treatment": "Apply appropriate fungicides. Remove and destroy infected debris.",
        "Fertilizer": "Down to Earth Tomato Fertilizer 4-7-5",
        "Medicine": "Switch Fungicide (cyprodinil + fludioxonil)"
    },
    "Tomato - Tomato Yellow Leaf Curl Virus": {
        "Cause": "Tomato yellow leaf curl virus (TYLCV), spread by whiteflies",
        "Treatment": "Control whiteflies. Use resistant varieties.",
        "Fertilizer": "E.B. Stone Tomato & Vegetable Food 4-5-3",
        "Medicine": "Insecticidal soap + sticky traps; remove infected plants."
    },
    "Tomato - Tomato mosaic virus": {
        "Cause": "Tomato mosaic virus (ToMV)",
        "Treatment": "Use virus-free seeds. Disinfect tools and hands. Remove infected plants.",
        "Fertilizer": "Osmocote Smart-Release Vegetable Food 14-14-14",
        "Medicine": "No cure; sanitize tools and remove infected plants."
    },
    "Tomato - healthy": {
        "Cause": "No disease detected.",
        "Treatment": "Maintain regular monitoring and proper crop management practices.",
        "Fertilizer": "Tomato-Tone or Miracle-Gro Tomato Plant Food",
        "Medicine": "Standard care + crop monitoring."
    }
}

def get_treatment(disease_name):
    return treatment_data.get(disease_name, None)
