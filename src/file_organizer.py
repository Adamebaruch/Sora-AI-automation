"""File organization system for Adobe Stock workflow."""
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import re

from .config import Config
from .logger import setup_logger

logger = setup_logger()

class FileOrganizer:
    """Organizes generated images into daily folders with metadata."""

    def __init__(self, base_output_dir: Optional[Path] = None):
        self.base_dir = base_output_dir or Config.OUTPUT_DIR
        self.today = datetime.now()
        self.daily_folder = self._get_daily_folder()

    def _get_daily_folder(self) -> Path:
        """Get or create today's folder."""
        folder_name = self.today.strftime("%Y-%m-%d")
        daily_path = self.base_dir / folder_name
        daily_path.mkdir(parents=True, exist_ok=True)
        return daily_path

    def _sanitize_filename(self, text: str, max_length: int = 50) -> str:
        """Sanitize text for use in filenames."""
        # Remove or replace invalid characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '', text)
        sanitized = re.sub(r'\s+', '_', sanitized.strip())
        sanitized = re.sub(r'[^\w\-_.]', '', sanitized)

        # Limit length
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length].rstrip('_-.')

        return sanitized or "untitled"

    def organize_session_results(self, session_data: Dict) -> Dict:
        """Organize all results from a generation session."""
        logger.info(f"📁 Organizing files for session in {self.daily_folder}")

        session_summary = {
            'session_date': self.today.isoformat(),
            'daily_folder': str(self.daily_folder),
            'total_prompts': 0,
            'total_images': 0,
            'successful_generations': 0,
            'failed_generations': 0,
            'services_used': [],
            'organized_files': []
        }

        # Create main subdirectories
        subdirs = self._create_subdirectories()

        # Process each prompt result
        for prompt_idx, prompt_result in enumerate(session_data.get('results', []), 1):
            try:
                organized_prompt = self._organize_prompt_results(prompt_result, prompt_idx, subdirs)
                session_summary['organized_files'].append(organized_prompt)
                session_summary['total_images'] += organized_prompt.get('image_count', 0)

                if organized_prompt.get('success', False):
                    session_summary['successful_generations'] += 1
                else:
                    session_summary['failed_generations'] += 1

            except Exception as e:
                logger.error(f"❌ Failed to organize prompt {prompt_idx}: {e}")
                session_summary['failed_generations'] += 1

        # Update summary statistics
        session_summary['total_prompts'] = len(session_data.get('results', []))
        session_summary['services_used'] = list(set(
            service for result in session_summary['organized_files']
            for service in result.get('services_used', [])
        ))

        # Save session summary
        self._save_session_summary(session_summary)

        logger.info(f"✅ Session organized: {session_summary['successful_generations']}/{session_summary['total_prompts']} prompts successful")
        return session_summary

    def _create_subdirectories(self) -> Dict[str, Path]:
        """Create organized subdirectory structure."""
        subdirs = {
            'originals': self.daily_folder / 'originals',
            'upscaled': self.daily_folder / 'upscaled',
            'by_service': self.daily_folder / 'by_service',
            'metadata': self.daily_folder / 'metadata',
            'failed': self.daily_folder / 'failed'
        }

        for subdir in subdirs.values():
            subdir.mkdir(parents=True, exist_ok=True)

        # Create service-specific folders
        services = ['chatgpt', 'grok', 'firefly']
        for service in services:
            (subdirs['by_service'] / service).mkdir(parents=True, exist_ok=True)
            (subdirs['by_service'] / service / 'originals').mkdir(parents=True, exist_ok=True)
            (subdirs['by_service'] / service / 'upscaled').mkdir(parents=True, exist_ok=True)

        return subdirs

    def _organize_prompt_results(self, prompt_result: Dict, prompt_idx: int, subdirs: Dict[str, Path]) -> Dict:
        """Organize results for a single prompt."""
        prompt_text = prompt_result.get('prompt', f'prompt_{prompt_idx}')
        sanitized_prompt = self._sanitize_filename(prompt_text)

        organized_result = {
            'prompt_index': prompt_idx,
            'prompt_text': prompt_text,
            'sanitized_prompt': sanitized_prompt,
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'image_count': 0,
            'services_used': [],
            'files': {
                'originals': [],
                'upscaled': [],
                'by_service': {},
                'metadata': None
            },
            'errors': []
        }

        # Process results from each service
        for service_name, service_result in prompt_result.get('service_results', {}).items():
            try:
                if service_result.get('status') == 'success':
                    organized_service = self._organize_service_results(
                        service_result, service_name, sanitized_prompt, prompt_idx, subdirs
                    )
                    organized_result['services_used'].append(service_name)
                    organized_result['files']['by_service'][service_name] = organized_service
                    organized_result['image_count'] += len(organized_service.get('files', []))
                    organized_result['success'] = True
                else:
                    organized_result['errors'].append({
                        'service': service_name,
                        'error': service_result.get('error', 'Unknown error')
                    })

            except Exception as e:
                logger.error(f"❌ Failed to organize {service_name} results: {e}")
                organized_result['errors'].append({
                    'service': service_name,
                    'error': str(e)
                })

        # Save prompt metadata
        metadata_path = self._save_prompt_metadata(organized_result, subdirs['metadata'])
        organized_result['files']['metadata'] = str(metadata_path) if metadata_path else None

        return organized_result

    def _organize_service_results(self, service_result: Dict, service_name: str,
                                 sanitized_prompt: str, prompt_idx: int, subdirs: Dict[str, Path]) -> Dict:
        """Organize results from a specific service."""
        service_files = {
            'service': service_name,
            'files': []
        }

        # Process each processed image
        for img_idx, processed_image in enumerate(service_result.get('processed_images', []), 1):
            if processed_image.get('status') != 'success':
                continue

            try:
                # Generate base filename
                base_filename = f"{sanitized_prompt}_{service_name}_{prompt_idx:02d}_{img_idx:02d}"
                timestamp = datetime.now().strftime("%H%M%S")

                # Organize original file
                original_path = processed_image.get('original_path')
                if original_path and Path(original_path).exists():
                    new_original = self._copy_file_to_organized_location(
                        Path(original_path),
                        subdirs['originals'],
                        f"{base_filename}_original_{timestamp}.jpg"
                    )

                    # Copy to service folder
                    service_original = self._copy_file_to_organized_location(
                        Path(original_path),
                        subdirs['by_service'] / service_name / 'originals',
                        f"{base_filename}_original_{timestamp}.jpg"
                    )

                # Organize upscaled file
                upscaled_path = processed_image.get('upscaled_path')
                new_upscaled = None
                service_upscaled = None

                if upscaled_path and Path(upscaled_path).exists():
                    new_upscaled = self._copy_file_to_organized_location(
                        Path(upscaled_path),
                        subdirs['upscaled'],
                        f"{base_filename}_upscaled_{timestamp}.jpg"
                    )

                    # Copy to service folder
                    service_upscaled = self._copy_file_to_organized_location(
                        Path(upscaled_path),
                        subdirs['by_service'] / service_name / 'upscaled',
                        f"{base_filename}_upscaled_{timestamp}.jpg"
                    )

                file_info = {
                    'image_index': img_idx,
                    'base_filename': base_filename,
                    'original_url': processed_image.get('url'),
                    'files': {
                        'original': str(new_original) if new_original else None,
                        'upscaled': str(new_upscaled) if new_upscaled else None,
                        'service_original': str(service_original) if service_original else None,
                        'service_upscaled': str(service_upscaled) if service_upscaled else None
                    },
                    'image_info': processed_image.get('original_info', {}),
                    'upscaled_info': processed_image.get('upscaled_info', {}),
                    'hash': processed_image.get('hash', ''),
                    'adobe_stock_ready': bool(new_upscaled)  # Has upscaled version
                }

                service_files['files'].append(file_info)

            except Exception as e:
                logger.error(f"❌ Failed to organize image {img_idx}: {e}")

        return service_files

    def _copy_file_to_organized_location(self, source_path: Path, dest_dir: Path, filename: str) -> Optional[Path]:
        """Copy file to organized location with error handling."""
        try:
            dest_path = dest_dir / filename
            dest_dir.mkdir(parents=True, exist_ok=True)

            if source_path.exists():
                shutil.copy2(source_path, dest_path)
                logger.debug(f"📋 Copied: {filename}")
                return dest_path
            else:
                logger.warning(f"⚠️ Source file not found: {source_path}")
                return None

        except Exception as e:
            logger.error(f"❌ Failed to copy {source_path} to {dest_dir}/{filename}: {e}")
            return None

    def _save_prompt_metadata(self, organized_result: Dict, metadata_dir: Path) -> Optional[Path]:
        """Save metadata for a prompt."""
        try:
            sanitized_prompt = organized_result['sanitized_prompt']
            prompt_idx = organized_result['prompt_index']
            timestamp = datetime.now().strftime("%H%M%S")

            metadata_filename = f"{sanitized_prompt}_{prompt_idx:02d}_{timestamp}.json"
            metadata_path = metadata_dir / metadata_filename

            # Add Adobe Stock metadata
            adobe_metadata = self._generate_adobe_stock_metadata(organized_result)
            organized_result['adobe_stock_metadata'] = adobe_metadata

            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(organized_result, f, indent=2, ensure_ascii=False)

            logger.debug(f"💾 Saved metadata: {metadata_filename}")
            return metadata_path

        except Exception as e:
            logger.error(f"❌ Failed to save metadata: {e}")
            return None

    def _generate_adobe_stock_metadata(self, organized_result: Dict) -> Dict:
        """Generate Adobe Stock-ready metadata."""
        prompt_text = organized_result['prompt_text']

        # Generate keywords from prompt
        keywords = self._extract_keywords_from_prompt(prompt_text)

        # Determine category based on prompt content
        category = self._determine_category(prompt_text)

        adobe_metadata = {
            'title': prompt_text[:100],  # Adobe Stock title limit
            'keywords': keywords[:50],   # Adobe Stock keyword limit
            'category': category,
            'description': f"AI-generated image: {prompt_text}",
            'content_type': 'Illustration',
            'editorial_use': False,
            'model_release': False,  # AI-generated doesn't need model release
            'property_release': False,
            'generated_date': organized_result['timestamp'],
            'ai_generated': True
        }

        return adobe_metadata

    def _extract_keywords_from_prompt(self, prompt: str) -> List[str]:
        """Extract relevant keywords from prompt for Adobe Stock."""
        # Simple keyword extraction - could be enhanced with NLP
        words = re.findall(r'\b[a-zA-Z]{3,}\b', prompt.lower())

        # Common stop words to filter out
        stop_words = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'from', 'up', 'about', 'into', 'through', 'during', 'before', 'after', 'above',
            'below', 'between', 'among', 'this', 'that', 'these', 'those', 'image', 'picture'
        }

        keywords = [word for word in words if word not in stop_words and len(word) > 2]

        # Remove duplicates while preserving order
        unique_keywords = list(dict.fromkeys(keywords))

        return unique_keywords[:20]  # Limit to reasonable number

    def _determine_category(self, prompt: str) -> str:
        """Determine Adobe Stock category based on prompt content."""
        prompt_lower = prompt.lower()

        category_keywords = {
            'Animals': ['animal', 'dog', 'cat', 'bird', 'horse', 'wildlife', 'pet'],
            'Architecture': ['building', 'house', 'skyscraper', 'bridge', 'architecture'],
            'Arts': ['art', 'painting', 'sculpture', 'artistic', 'creative'],
            'Beauty/Fashion': ['fashion', 'beauty', 'model', 'style', 'makeup'],
            'Business': ['business', 'office', 'meeting', 'corporate', 'finance'],
            'Food': ['food', 'cooking', 'restaurant', 'meal', 'ingredient'],
            'Holidays': ['holiday', 'christmas', 'halloween', 'celebration'],
            'Nature': ['nature', 'landscape', 'forest', 'mountain', 'ocean', 'sunset'],
            'People': ['person', 'people', 'portrait', 'family', 'child'],
            'Sports': ['sport', 'athlete', 'game', 'competition', 'fitness'],
            'Technology': ['technology', 'computer', 'robot', 'digital', 'tech'],
            'Transportation': ['car', 'plane', 'train', 'transportation', 'vehicle']
        }

        for category, keywords in category_keywords.items():
            if any(keyword in prompt_lower for keyword in keywords):
                return category

        return 'Illustrations/Clip-Art'  # Default category

    def _save_session_summary(self, summary: Dict):
        """Save overall session summary."""
        try:
            summary_path = self.daily_folder / 'session_summary.json'
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)

            logger.info(f"📊 Session summary saved: {summary_path}")

        except Exception as e:
            logger.error(f"❌ Failed to save session summary: {e}")

    def cleanup_temp_files(self):
        """Clean up temporary download files."""
        try:
            temp_dir = Config.OUTPUT_DIR / "temp_downloads"
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
                logger.info("🧹 Cleaned up temporary files")
        except Exception as e:
            logger.warning(f"⚠️ Failed to cleanup temp files: {e}")

    def get_daily_statistics(self) -> Dict:
        """Get statistics for today's generation session."""
        try:
            summary_path = self.daily_folder / 'session_summary.json'
            if summary_path.exists():
                with open(summary_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return {'message': 'No session data found for today'}

        except Exception as e:
            logger.error(f"❌ Failed to get daily statistics: {e}")
            return {'error': str(e)}