"""Disease information, prevention tips and care recommendations for every class.

General guidance only. Local pesticide rules and product labels differ between
regions, so always confirm with a local agriculture officer / extension service
(in India: the nearest Krishi Vigyan Kendra) before spraying anything.
"""
import config

GENERAL_DISCLAIMER = (
    "LeafCare AI is a screening aid, not a diagnosis. Confirm serious or spreading problems with a "
    "local agriculture expert, and follow the label and local regulations for any crop-protection product."
)

DISEASES = {
    "Healthy": {
        "kind": "No disease detected", "cause": "-", "urgency": "None",
        "summary": "The leaf shows an even green colour with no clear lesion pattern.",
        "symptoms": ["Uniform green colour", "No spots, rings, curling or mottling", "Firm, flat leaf surface"],
        "conditions": "Healthy plants still need steady watering, light and nutrition.",
        "prevention": ["Water at the base of the plant, in the morning", "Space and stake plants for air flow",
                       "Rotate tomatoes with non-solanaceous crops every year", "Buy certified disease-free seedlings"],
        "care": ["Scout leaves (top and underside) once or twice a week", "Feed according to a soil test",
                 "Remove weeds that host pests and viruses", "Keep scanning new leaves so problems are caught early"],
    },
    "Bacterial Spot": {
        "kind": "Bacterial", "cause": "Xanthomonas species", "urgency": "Moderate",
        "summary": "Small, dark, water-soaked spots that spread in warm, wet weather and also mark fruit.",
        "symptoms": ["Small dark spots, often with a yellow halo", "Spots may crack or drop out, leaving a shot-hole look",
                     "Rough, scabby spots on fruit", "Heavy infection causes leaf drop"],
        "conditions": "Warm temperatures, splashing rain or overhead irrigation, infected seed or seedlings.",
        "prevention": ["Use certified clean seed and healthy transplants", "Avoid overhead watering",
                       "Rotate crops for at least 1-2 years", "Do not work in the field when leaves are wet"],
        "care": ["Remove and destroy badly infected leaves", "Copper-based sprays can slow spread when used early and on label",
                 "Disinfect tools between plants", "Bury or remove crop residue after harvest"],
    },
    "Early Blight": {
        "kind": "Fungal", "cause": "Alternaria solani", "urgency": "Moderate",
        "summary": "Brown spots with ring-like bands that start on the oldest, lowest leaves.",
        "symptoms": ["Brown spots with concentric rings (bullseye look)", "Yellow area around each spot",
                     "Lower leaves affected first", "Dark sunken lesions on stems and fruit shoulders"],
        "conditions": "Warm, humid weather with alternating wet and dry periods; stressed or heavily fruiting plants.",
        "prevention": ["Rotate crops (2-3 years)", "Mulch to stop soil splash", "Stake plants and prune lower leaves",
                       "Keep plants well fed and watered"],
        "care": ["Remove infected lower leaves", "Protectant fungicides (for example chlorothalonil or mancozeb) "
                 "can be used on label", "Water at soil level", "Clear fallen leaves at season end"],
    },
    "Late Blight": {
        "kind": "Oomycete (water mould)", "cause": "Phytophthora infestans", "urgency": "High",
        "summary": "A fast-moving disease that can destroy a crop in days during cool, wet weather.",
        "symptoms": ["Large, greasy, grey-green to brown patches", "White fuzzy growth under leaves in humid air",
                     "Dark brown lesions on stems", "Firm, brown, greasy patches on fruit"],
        "conditions": "Cool nights, high humidity, rain or heavy dew. Spreads by wind-borne spores.",
        "prevention": ["Plant resistant varieties where available", "Improve spacing and air flow",
                       "Avoid wetting leaves", "Do not leave volunteer tomato or potato plants"],
        "care": ["Act quickly: remove and bag infected plants, do not compost them",
                 "Protectant or systemic fungicides must be applied before or very early in infection, on label",
                 "Tell neighbouring growers - spores travel", "Check potatoes grown nearby"],
    },
    "Leaf Mold": {
        "kind": "Fungal", "cause": "Passalora fulva (Cladosporium fulvum)", "urgency": "Moderate",
        "summary": "Pale spots on top of the leaf with olive-brown velvety mould underneath; common in humid greenhouses.",
        "symptoms": ["Pale green or yellow patches on the upper surface", "Olive to grey-brown velvety growth underneath",
                     "Leaves curl, wither and drop", "Usually begins on older leaves"],
        "conditions": "Relative humidity above about 85%, poor ventilation, warm temperatures.",
        "prevention": ["Ventilate greenhouses and lower humidity", "Wider plant spacing and pruning",
                       "Water early in the day", "Choose resistant varieties"],
        "care": ["Remove affected leaves", "Improve air movement immediately", "Fungicides can help on label",
                 "Clean greenhouse structures between crops"],
    },
    "Septoria Leaf Spot": {
        "kind": "Fungal", "cause": "Septoria lycopersici", "urgency": "Moderate",
        "summary": "Many small circular spots with dark edges and pale centres, starting on lower leaves.",
        "symptoms": ["Numerous small round spots (about 2-5 mm)", "Pale grey centre with a dark border",
                     "Tiny black dots inside spots", "Heavy infection yellows and drops lower leaves"],
        "conditions": "Warm, wet weather and splashing water; survives on crop debris.",
        "prevention": ["Rotate crops for 2-3 years", "Mulch and stake plants", "Avoid overhead irrigation",
                       "Control nightshade weeds"],
        "care": ["Remove infected lower leaves", "Protectant fungicides on label", "Clean up debris after harvest",
                 "Do not handle wet plants"],
    },
    "Spider Mite Damage": {
        "kind": "Pest (not a disease)", "cause": "Two-spotted spider mite, Tetranychus urticae", "urgency": "Moderate",
        "summary": "Tiny mites suck leaf contents, causing speckling and bronzing, mostly in hot, dry, dusty conditions.",
        "symptoms": ["Fine pale speckles (stippling)", "Leaves turn bronze or yellow and dry",
                     "Fine webbing under leaves in heavy attacks", "Tiny moving dots under the leaf with a hand lens"],
        "conditions": "Hot, dry weather, dusty plants, water-stressed crops.",
        "prevention": ["Keep plants well watered", "Wash dust off leaves", "Avoid broad-spectrum insecticides that kill natural enemies",
                       "Control weeds around the crop"],
        "care": ["Spray the underside of leaves with a strong jet of water", "Insecticidal soap or neem oil can help",
                 "Use miticides only on label, rotating modes of action", "Predatory mites are an option in greenhouses"],
    },
    "Target Spot": {
        "kind": "Fungal", "cause": "Corynespora cassiicola", "urgency": "Moderate",
        "summary": "Brown spots with ring patterns that look like early blight and appear on leaves, stems and fruit.",
        "symptoms": ["Brown spots with light centres and concentric rings", "Spots can merge into large dead patches",
                     "Leaf yellowing and drop", "Pitted spots on fruit"],
        "conditions": "Warm, humid weather with long leaf wetness; dense canopies.",
        "prevention": ["Open canopy with pruning and staking", "Rotate crops", "Avoid overhead watering",
                       "Remove crop residue"],
        "care": ["Remove infected leaves", "Fungicides on label if the disease spreads", "Improve air flow",
                 "Because it looks like early blight, confirm the diagnosis before choosing a product"],
    },
    "Tomato Yellow Leaf Curl Virus": {
        "kind": "Viral", "cause": "Begomovirus spread by whiteflies (Bemisia tabaci)", "urgency": "High",
        "summary": "Leaves curl upward and turn yellow, plants stay small and produce little fruit. There is no cure.",
        "symptoms": ["Upward curling, yellow leaf edges", "Small, crumpled, thick leaves", "Stunted plant growth",
                     "Flowers drop and fruit set falls sharply"],
        "conditions": "Whitefly populations; infection of young plants causes the worst losses.",
        "prevention": ["Use virus-resistant or tolerant varieties", "Insect-proof nets on nurseries and tunnels",
                       "Reflective mulch to deter whiteflies", "Remove weeds and old crops that host whiteflies"],
        "care": ["Remove and destroy infected plants early", "Control whiteflies (yellow sticky traps, "
                 "neem or approved insecticides on label)", "Never plant new seedlings beside infected plants",
                 "Keep a whitefly-free period between crops"],
    },
    "Tomato Mosaic Virus": {
        "kind": "Viral", "cause": "Tomato mosaic virus (a tobamovirus)", "urgency": "High",
        "summary": "Light and dark green mottling with distorted leaves. It spreads by touch, tools and seed and cannot be cured.",
        "symptoms": ["Mosaic pattern of light and dark green patches", "Narrow, fern-like or twisted leaves",
                     "Stunted plants", "Uneven ripening and marked fruit"],
        "conditions": "Spreads on hands, tools, clothes and seed; the virus survives a long time on surfaces and debris.",
        "prevention": ["Use certified virus-free seed and resistant varieties", "Wash hands with soap before handling plants",
                       "Disinfect tools and stakes", "Do not handle tomatoes after using tobacco without washing"],
        "care": ["Remove and destroy infected plants (do not compost)", "Clean greenhouse surfaces and tools",
                 "Rotate crops and remove root debris", "Work on healthy plants first, infected ones last"],
    },
}


def slugify(name: str) -> str:
    return name.lower().replace(" ", "-")


def all_diseases():
    """List of dicts in model-class order, each including its name and slug."""
    return [{"name": n, "slug": slugify(n), **DISEASES[n]} for n in config.CLASS_NAMES]


def get_disease(slug: str):
    for d in all_diseases():
        if d["slug"] == slug:
            return d
    return None


def severity_advice(label: str, severity: str) -> str:
    """Short, plain advice that combines the predicted class and the estimated severity."""
    if label == "Healthy":
        return "No treatment is needed. Keep scouting regularly."
    base = {
        "Low": "Early stage. Removing affected leaves and improving air flow and watering habits may be enough.",
        "Moderate": "Spreading. Remove affected leaves now, review the prevention steps, and consider an approved treatment.",
        "High": "Large affected area. Act quickly, isolate or remove badly affected plants, and get local expert advice.",
    }[severity]
    if DISEASES[label]["urgency"] == "High":
        base += f" {label} is fast-moving or incurable, so do not wait."
    return base
