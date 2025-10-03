"""Image download, validation, and processing utilities."""
import os
import hashlib
import requests
import time
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from typing import List, Dict, Optional, Tuple
import mimetypes

from PIL import Image, ImageEnhance
import base64

from .config import Config
from .logger import setup_logger

logger = setup_logger()

class ImageProcessor:
    """Handles image download, validation, and processing."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })

    def download_image(self, url: str, filename: str, output_dir: Path) -> Optional[Path]:
        """Download an image from URL."""
        try:
            logger.info(f"⬇️ Downloading image: {filename}")

            # Handle data URLs (base64 encoded images)
            if url.startswith('data:image'):
                return self._save_data_url(url, filename, output_dir)

            # Handle blob URLs (need to be handled differently)
            if url.startswith('blob:'):
                logger.warning(f"⚠️ Blob URL detected, cannot download directly: {url}")
                return None

            # Regular HTTP/HTTPS URLs
            response = self.session.get(url, timeout=Config.DOWNLOAD_TIMEOUT, stream=True)
            response.raise_for_status()

            # Check if it's actually an image
            content_type = response.headers.get('content-type', '')
            if not content_type.startswith('image/'):
                logger.warning(f"⚠️ URL does not point to an image: {content_type}")
                return None

            # Determine file extension from content type
            extension = self._get_extension_from_content_type(content_type)
            if not filename.endswith(extension):
                filename = f"{filename}{extension}"

            output_path = output_dir / filename
            output_dir.mkdir(parents=True, exist_ok=True)

            # Download with progress
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            if downloaded % (8192 * 10) == 0:  # Log every ~80KB
                                logger.debug(f"📊 Download progress: {progress:.1f}%")

            logger.info(f"✅ Downloaded: {output_path} ({downloaded} bytes)")
            return output_path

        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Failed to download {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error downloading {url}: {e}")
            return None

    def _save_data_url(self, data_url: str, filename: str, output_dir: Path) -> Optional[Path]:
        """Save a data URL (base64 encoded image) to file."""
        try:
            # Parse data URL: data:image/png;base64,<data>
            header, data = data_url.split(',', 1)
            mime_type = header.split(';')[0].split(':')[1]

            # Get extension from MIME type
            extension = self._get_extension_from_content_type(mime_type)
            if not filename.endswith(extension):
                filename = f"{filename}{extension}"

            # Decode base64 data
            image_data = base64.b64decode(data)

            output_path = output_dir / filename
            output_dir.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'wb') as f:
                f.write(image_data)

            logger.info(f"✅ Saved data URL image: {output_path} ({len(image_data)} bytes)")
            return output_path

        except Exception as e:
            logger.error(f"❌ Failed to save data URL: {e}")
            return None

    def _get_extension_from_content_type(self, content_type: str) -> str:
        """Get file extension from content type."""
        extension_map = {
            'image/jpeg': '.jpg',
            'image/jpg': '.jpg',
            'image/png': '.png',
            'image/gif': '.gif',
            'image/webp': '.webp',
            'image/bmp': '.bmp',
            'image/tiff': '.tiff'
        }
        return extension_map.get(content_type.lower(), '.jpg')

    def validate_image(self, image_path: Path) -> bool:
        """Validate that the file is a proper image."""
        try:
            with Image.open(image_path) as img:
                # Try to load the image
                img.verify()

            # Reopen for size check (verify() closes the image)
            with Image.open(image_path) as img:
                width, height = img.size

                # Check minimum dimensions
                if width < 100 or height < 100:
                    logger.warning(f"⚠️ Image too small: {width}x{height}")
                    return False

                # Check file size
                file_size = image_path.stat().st_size
                if file_size < 1024:  # Less than 1KB
                    logger.warning(f"⚠️ Image file too small: {file_size} bytes")
                    return False

                logger.info(f"✅ Valid image: {width}x{height}, {file_size} bytes")
                return True

        except Exception as e:
            logger.error(f"❌ Image validation failed for {image_path}: {e}")
            return False

    def upscale_image(self, input_path: Path, output_path: Path, factor: int = 2) -> bool:
        """Upscale an image by the specified factor using high-quality interpolation."""
        try:
            logger.info(f"🔍 Upscaling image: {input_path.name} (factor: {factor}x)")

            with Image.open(input_path) as img:
                # Convert to RGB if needed (for JPEG compatibility)
                if img.mode in ('RGBA', 'P'):
                    # Create white background for transparency
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')

                # Calculate new dimensions
                original_width, original_height = img.size
                new_width = original_width * factor
                new_height = original_height * factor

                logger.info(f"📐 Resizing from {original_width}x{original_height} to {new_width}x{new_height}")

                # Upscale using high-quality Lanczos resampling
                upscaled = img.resize(
                    (new_width, new_height),
                    Image.Resampling.LANCZOS
                )

                # Optional: Apply slight sharpening to enhance details
                enhancer = ImageEnhance.Sharpness(upscaled)
                upscaled = enhancer.enhance(1.1)  # Slight sharpening

                # Save with high quality
                output_path.parent.mkdir(parents=True, exist_ok=True)
                upscaled.save(
                    output_path,
                    format='JPEG',
                    quality=Config.IMAGE_QUALITY,
                    optimize=True
                )

                # Verify the upscaled image
                if self.validate_image(output_path):
                    file_size = output_path.stat().st_size
                    logger.info(f"✅ Upscaled successfully: {output_path.name} ({file_size} bytes)")
                    return True
                else:
                    logger.error(f"❌ Upscaled image validation failed: {output_path}")
                    return False

        except Exception as e:
            logger.error(f"❌ Failed to upscale image {input_path}: {e}")
            return False

    def get_image_info(self, image_path: Path) -> Dict:
        """Get detailed information about an image."""
        try:
            with Image.open(image_path) as img:
                info = {
                    'filename': image_path.name,
                    'format': img.format,
                    'mode': img.mode,
                    'size': img.size,
                    'width': img.size[0],
                    'height': img.size[1],
                    'file_size': image_path.stat().st_size,
                    'modified_time': image_path.stat().st_mtime
                }

                # Add EXIF data if available
                if hasattr(img, '_getexif') and img._getexif():
                    info['has_exif'] = True
                else:
                    info['has_exif'] = False

                return info

        except Exception as e:
            logger.error(f"❌ Failed to get image info for {image_path}: {e}")
            return {}

    def calculate_hash(self, image_path: Path) -> str:
        """Calculate SHA-256 hash of an image for duplicate detection."""
        try:
            with open(image_path, 'rb') as f:
                file_hash = hashlib.sha256()
                while chunk := f.read(8192):
                    file_hash.update(chunk)
                return file_hash.hexdigest()
        except Exception as e:
            logger.error(f"❌ Failed to calculate hash for {image_path}: {e}")
            return ""

    def batch_process_images(self, image_urls: List[str], base_filename: str,
                           output_dir: Path, service_name: str = "") -> List[Dict]:
        """Process multiple images from URLs."""
        results = []

        for i, url in enumerate(image_urls, 1):
            try:
                # Generate filename
                filename = f"{base_filename}_{service_name}_{i:02d}" if service_name else f"{base_filename}_{i:02d}"

                # Download original
                original_path = self.download_image(url, f"{filename}_original", output_dir / "originals")

                if not original_path:
                    results.append({
                        'url': url,
                        'status': 'failed',
                        'error': 'Download failed'
                    })
                    continue

                # Validate original
                if not self.validate_image(original_path):
                    results.append({
                        'url': url,
                        'status': 'failed',
                        'error': 'Invalid image',
                        'original_path': original_path
                    })
                    continue

                # Upscale
                upscaled_path = output_dir / "upscaled" / f"{filename}_upscaled.jpg"
                upscale_success = self.upscale_image(original_path, upscaled_path, Config.UPSCALE_FACTOR)

                # Get image info
                original_info = self.get_image_info(original_path)
                upscaled_info = self.get_image_info(upscaled_path) if upscale_success else {}

                # Calculate hash for duplicate detection
                image_hash = self.calculate_hash(original_path)

                result = {
                    'url': url,
                    'status': 'success',
                    'original_path': original_path,
                    'upscaled_path': upscaled_path if upscale_success else None,
                    'upscale_success': upscale_success,
                    'original_info': original_info,
                    'upscaled_info': upscaled_info,
                    'hash': image_hash,
                    'filename_base': filename
                }

                results.append(result)
                logger.info(f"✅ Processed image {i}/{len(image_urls)}: {filename}")

            except Exception as e:
                logger.error(f"❌ Failed to process image {i}/{len(image_urls)}: {e}")
                results.append({
                    'url': url,
                    'status': 'error',
                    'error': str(e)
                })

        return results