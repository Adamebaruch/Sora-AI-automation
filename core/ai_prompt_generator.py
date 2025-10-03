"""AI-powered prompt generator for image creation."""
import random
import logging
from datetime import datetime
import hashlib
import time

logger = logging.getLogger(__name__)

class AIPromptGenerator:
    def __init__(self):
        # Dynamic seed for uniqueness
        self.seed = int(time.time())
        random.seed(self.seed)

        # Generated prompts tracking to ensure uniqueness
        self.generated_prompts = set()

        # Dynamic vocabulary banks for intelligent prompt generation
        self.vocabulary = {
            # People and subjects
            "professions": [
                "architect", "engineer", "designer", "consultant", "analyst", "manager",
                "developer", "researcher", "artist", "writer", "photographer", "chef",
                "doctor", "lawyer", "teacher", "scientist", "entrepreneur", "investor"
            ],
            "demographics": [
                "young professional", "experienced executive", "mid-career specialist",
                "senior expert", "industry leader", "team member", "freelancer",
                "startup founder", "corporate executive", "creative professional"
            ],
            "ethnicities": [
                "Asian", "African American", "Hispanic", "Caucasian", "Middle Eastern",
                "Indian", "Native American", "multiracial", "international"
            ],

            # Environments and settings
            "indoor_spaces": [
                "modern office", "conference room", "startup workspace", "home office",
                "co-working space", "meeting room", "creative studio", "laboratory",
                "library", "cafe", "restaurant", "hotel lobby", "reception area"
            ],
            "outdoor_spaces": [
                "urban plaza", "city street", "rooftop terrace", "park bench",
                "campus quad", "waterfront", "mountain view", "forest clearing",
                "beach setting", "architectural exterior", "public square"
            ],

            # Lighting and atmosphere
            "lighting": [
                "natural window light", "golden hour lighting", "soft studio lighting",
                "dramatic lighting", "ambient lighting", "professional lighting",
                "warm lighting", "bright daylight", "filtered sunlight", "LED lighting"
            ],
            "moods": [
                "confident", "focused", "collaborative", "innovative", "professional",
                "relaxed", "energetic", "contemplative", "successful", "approachable"
            ],

            # Activities and actions
            "business_activities": [
                "presenting to team", "analyzing data", "brainstorming ideas",
                "reviewing documents", "using laptop", "taking phone call",
                "writing notes", "pointing to screen", "shaking hands", "leading meeting"
            ],
            "lifestyle_activities": [
                "reading book", "drinking coffee", "taking notes", "using smartphone",
                "looking thoughtful", "smiling warmly", "gesturing naturally",
                "working on project", "organizing materials", "reviewing plans"
            ],

            # Objects and props
            "tech_objects": [
                "modern laptop", "tablet device", "smartphone", "wireless headphones",
                "smart watch", "digital camera", "presentation screen", "conference phone",
                "ergonomic keyboard", "high-end monitor", "VR headset", "drone"
            ],
            "business_objects": [
                "financial charts", "business documents", "coffee cup", "notebook",
                "pen and paper", "briefcase", "portfolio", "calculator",
                "desk organizer", "plant decoration", "motivational artwork"
            ],

            # Styles and aesthetics
            "photo_styles": [
                "corporate headshot", "lifestyle photography", "environmental portrait",
                "candid moment", "professional portrait", "documentary style",
                "artistic composition", "commercial photography", "editorial style"
            ],
            "compositions": [
                "close-up portrait", "medium shot", "three-quarter view",
                "full body shot", "overhead angle", "side profile", "dynamic angle",
                "symmetrical composition", "rule of thirds", "centered framing"
            ],

            # Colors and visual elements
            "color_schemes": [
                "warm earth tones", "cool blue palette", "monochromatic scheme",
                "high contrast", "soft pastels", "vibrant colors", "neutral tones",
                "dramatic shadows", "bright and airy", "rich saturated colors"
            ],

            # Abstract concepts
            "abstract_concepts": [
                "innovation", "growth", "success", "teamwork", "leadership",
                "creativity", "progress", "vision", "strategy", "connection",
                "transformation", "opportunity", "achievement", "collaboration"
            ],
            "abstract_visuals": [
                "geometric patterns", "flowing lines", "organic shapes", "gradient effects",
                "light rays", "particle effects", "architectural elements", "natural textures",
                "technological interfaces", "data visualization", "network connections"
            ]
        }

        # AI prompt construction patterns for dynamic generation
        self.prompt_patterns = {
            "portraits": [
                "{ethnicity} {demographic} {profession}, {activity}, in {setting}, {photo_style}, {lighting}, {composition}",
                "{demographic} {profession}, {mood} expression, {setting} background, {photo_style}, {color_scheme}",
                "Professional {ethnicity} {profession}, {activity}, {lighting}, {composition}, {mood} atmosphere",
                "{ethnicity} {demographic}, {activity} in {setting}, {photo_style}, {color_scheme} tones"
            ],
            "business": [
                "Business professionals {business_activity}, {setting}, {lighting}, {mood} atmosphere, {composition}",
                "Corporate team {business_activity} in {setting}, {photo_style}, {color_scheme}",
                "{demographic} {business_activity} with {business_objects}, {setting}, {lighting}",
                "Professional {business_activity} scene, {setting}, {mood} environment, {composition}"
            ],
            "technology": [
                "{tech_objects} in {setting}, {photo_style}, {lighting}, {color_scheme}",
                "Modern {tech_objects} with {abstract_visuals}, {composition}, {color_scheme}",
                "High-tech {tech_objects} setup, {setting}, {lighting}, {photo_style}",
                "{tech_objects} displaying {abstract_concepts}, {composition}, {color_scheme}"
            ],
            "lifestyle": [
                "Person {lifestyle_activities} in {setting}, {mood} atmosphere, {lighting}, {photo_style}",
                "{demographic} {lifestyle_activities}, {setting} background, {color_scheme}, {composition}",
                "Lifestyle scene of {lifestyle_activities} with {business_objects}, {lighting}, {mood}",
                "Peaceful {lifestyle_activities} moment, {setting}, {photo_style}, {color_scheme}"
            ],
            "abstract": [
                "Abstract {abstract_visuals} representing {abstract_concepts}, {color_scheme}, {composition}",
                "{abstract_concepts} visualization using {abstract_visuals}, {color_scheme} palette",
                "Creative {abstract_visuals} with {abstract_concepts} theme, {composition}, {color_scheme}",
                "Conceptual {abstract_concepts} through {abstract_visuals}, {lighting} effects"
            ]
        }

        # Stock photo quality descriptors
        self.quality_terms = [
            "high resolution", "professional quality", "commercial photography",
            "stock photo style", "clean composition", "excellent lighting",
            "sharp focus", "vibrant colors", "professional studio lighting",
            "commercial use ready", "marketing quality", "advertising style"
        ]

    def select_prompt_category(self):
        """Interactive category selection"""
        print("\n🎨 SELECT PROMPT CATEGORY:")
        categories = list(self.prompt_patterns.keys())
        for i, category in enumerate(categories, 1):
            print(f"{i}. {category.title()} - {self._get_category_description(category)}")

        print(f"{len(categories) + 1}. Mixed Categories - Generate from all categories")

        while True:
            try:
                choice = input(f"\nEnter your choice (1-{len(categories) + 1}): ").strip()
                choice_idx = int(choice) - 1

                if 0 <= choice_idx < len(categories):
                    selected_category = categories[choice_idx]
                    logger.info(f"✅ Selected category: {selected_category.title()}")
                    return selected_category
                elif choice_idx == len(categories):
                    logger.info("✅ Selected: Mixed Categories")
                    return "mixed"
                else:
                    print(f"❌ Invalid choice. Please enter 1-{len(categories) + 1}")

            except (ValueError, KeyboardInterrupt):
                if KeyboardInterrupt:
                    print("\n👋 Goodbye!")
                    exit(0)
                print("❌ Invalid input. Please enter a number.")

    def get_prompt_count(self):
        """Get number of prompts to generate"""
        print("\n🔢 HOW MANY PROMPTS TO GENERATE:")
        print("Enter the number of unique prompts to create (e.g., 100, 500, 1000)")

        while True:
            try:
                count = input("\nEnter number of prompts: ").strip()
                count = int(count)

                if count > 0:
                    logger.info(f"✅ Will generate {count} unique prompts")
                    return count
                else:
                    print("❌ Please enter a positive number")

            except (ValueError, KeyboardInterrupt):
                if KeyboardInterrupt:
                    print("\n👋 Goodbye!")
                    exit(0)
                print("❌ Invalid input. Please enter a number.")

    def _get_category_description(self, category):
        """Get description for each category"""
        descriptions = {
            "portraits": "Professional headshots and people photography",
            "business": "Corporate meetings, teamwork, and office scenes",
            "technology": "Gadgets, devices, and tech concepts",
            "lifestyle": "Daily activities, hobbies, and wellness",
            "abstract": "Concepts, patterns, and artistic compositions"
        }
        return descriptions.get(category, "Creative prompts")

    def generate_prompts(self, category, count):
        """Generate specified number of unique prompts"""
        prompts = []

        logger.info(f"🎨 Generating {count} prompts in {category} category...")

        for i in range(count):
            if category == "mixed":
                # Randomly select category for each prompt
                selected_category = random.choice(list(self.categories.keys()))
                prompt = self._generate_single_prompt(selected_category)
            else:
                prompt = self._generate_single_prompt(category)

            # Add quality descriptor
            quality = random.choice(self.quality_terms)
            full_prompt = f"{prompt}, {quality}"

            prompts.append({
                'text': full_prompt,
                'category': category if category != "mixed" else selected_category,
                'index': i + 1
            })

            # Show progress every 50 prompts
            if (i + 1) % 50 == 0:
                logger.info(f"📝 Generated {i + 1}/{count} prompts...")

        logger.info(f"✅ Successfully generated {len(prompts)} unique prompts!")
        return prompts

    def _generate_single_prompt(self, category):
        """Generate a truly dynamic prompt for the specified category"""
        max_attempts = 50
        attempt = 0

        while attempt < max_attempts:
            # Select random pattern for this category
            pattern = random.choice(self.prompt_patterns[category])

            # Fill in the pattern with random vocabulary choices
            filled_pattern = self._fill_pattern_intelligently(pattern, category)

            # Create a unique hash for this prompt
            prompt_hash = hashlib.md5(filled_pattern.encode()).hexdigest()

            # Check if this exact prompt was already generated
            if prompt_hash not in self.generated_prompts:
                self.generated_prompts.add(prompt_hash)
                return filled_pattern

            attempt += 1

        # If we can't find a unique prompt after 50 attempts, create a fallback
        return self._create_fallback_prompt(category)

    def _fill_pattern_intelligently(self, pattern, category):
        """Intelligently fill pattern placeholders with contextually appropriate choices"""
        # Create a mapping of variables to vocabulary choices
        vocabulary_mapping = {
            'ethnicity': random.choice(self.vocabulary['ethnicities']),
            'demographic': random.choice(self.vocabulary['demographics']),
            'profession': random.choice(self.vocabulary['professions']),
            'activity': random.choice(self.vocabulary['lifestyle_activities'] if category == 'lifestyle'
                                    else self.vocabulary['business_activities']),
            'business_activity': random.choice(self.vocabulary['business_activities']),
            'lifestyle_activities': random.choice(self.vocabulary['lifestyle_activities']),
            'setting': random.choice(self.vocabulary['indoor_spaces'] + self.vocabulary['outdoor_spaces']),
            'photo_style': random.choice(self.vocabulary['photo_styles']),
            'lighting': random.choice(self.vocabulary['lighting']),
            'composition': random.choice(self.vocabulary['compositions']),
            'mood': random.choice(self.vocabulary['moods']),
            'color_scheme': random.choice(self.vocabulary['color_schemes']),
            'tech_objects': random.choice(self.vocabulary['tech_objects']),
            'business_objects': random.choice(self.vocabulary['business_objects']),
            'abstract_concepts': random.choice(self.vocabulary['abstract_concepts']),
            'abstract_visuals': random.choice(self.vocabulary['abstract_visuals'])
        }

        # Add some creative variations
        self._add_creative_variations(vocabulary_mapping, category)

        # Fill the pattern
        try:
            filled = pattern.format(**vocabulary_mapping)
            return filled
        except KeyError as e:
            # Handle missing keys gracefully
            logger.warning(f"Missing vocabulary key: {e}")
            return self._create_fallback_prompt(category)

    def _add_creative_variations(self, mapping, category):
        """Add creative variations and contextual adjustments"""
        # Add age ranges dynamically
        if 'age' in str(mapping.values()):
            ages = ['25', '28', '32', '35', '38', '42', '45', '48', '52', '55', '58', '62']
            mapping['age'] = random.choice(ages)

        # Intelligent context matching
        if category == 'business':
            # Business contexts prefer professional settings
            if 'outdoor' in mapping.get('setting', ''):
                mapping['setting'] = random.choice(self.vocabulary['indoor_spaces'])

        elif category == 'lifestyle':
            # Lifestyle can use both indoor and outdoor settings
            pass  # Keep original selection

        elif category == 'technology':
            # Tech prefers modern, clean settings
            tech_friendly_settings = [
                'modern office', 'startup workspace', 'laboratory', 'creative studio',
                'co-working space', 'innovation center', 'tech hub'
            ]
            mapping['setting'] = random.choice(tech_friendly_settings)

    def _create_fallback_prompt(self, category):
        """Create a fallback prompt when pattern filling fails"""
        fallbacks = {
            'portraits': "Professional headshot of business person, modern office setting, natural lighting, high quality commercial photography",
            'business': "Business professionals collaborating in modern office, professional atmosphere, commercial photography",
            'technology': "Modern technology device in clean professional setting, high-end commercial photography",
            'lifestyle': "Lifestyle photography of person in natural setting, warm lighting, professional quality",
            'abstract': "Abstract professional composition with modern design elements, commercial photography"
        }
        return fallbacks.get(category, "Professional commercial photography, high quality, stock photo style")

    def show_prompt_preview(self, prompts, count=5):
        """Show preview of generated prompts"""
        print(f"\n📋 PREVIEW OF GENERATED PROMPTS:")
        preview_count = min(count, len(prompts))

        for i in range(preview_count):
            prompt_text = prompts[i]['text']
            category = prompts[i]['category']
            preview_text = prompt_text[:80] + "..." if len(prompt_text) > 80 else prompt_text
            print(f"   {i+1}. [{category.title()}] {preview_text}")

        if len(prompts) > preview_count:
            print(f"   ... and {len(prompts) - preview_count} more unique prompts")

        print(f"\n✅ Ready to generate images for all {len(prompts)} prompts!")

        # Confirmation step
        confirm = input(f"\n🚀 Proceed to generate {len(prompts)} images? (y/n): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("❌ Generation cancelled")
            return False

        return True