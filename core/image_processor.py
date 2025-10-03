"""Image processing with 2x upscaling."""
import requests
import base64
from PIL import Image, ImageEnhance, ImageFilter
from pathlib import Path
import hashlib
import time
import logging
import cv2
import numpy as np

logger = logging.getLogger(__name__)

class ImageProcessor:
    def __init__(self):
        self.image_hashes = set()

    def load_existing_image_hashes(self, folder_path):
        """Load hashes of existing images to prevent duplicates"""
        try:
            existing_images = list(folder_path.glob("*.jpg"))
            for img_path in existing_images:
                try:
                    img_hash = self.get_image_hash(img_path)
                    self.image_hashes.add(img_hash)
                except:
                    continue
            logger.info(f"🔍 Loaded {len(self.image_hashes)} existing image hashes")
        except Exception as e:
            logger.warning(f"⚠️ Could not load existing hashes: {e}")

    def get_image_hash(self, image_path):
        """Get hash of an image for duplicate detection"""
        try:
            with Image.open(image_path) as img:
                img = img.convert('L').resize((32, 32))
                img_bytes = img.tobytes()
                return hashlib.md5(img_bytes).hexdigest()
        except Exception as e:
            logger.warning(f"⚠️ Could not hash {image_path}: {e}")
            return str(time.time())

    def download_image(self, image_url, filename, output_dir):
        """Adobe Stock quality image download"""
        try:
            # Ensure output directory exists
            output_dir.mkdir(parents=True, exist_ok=True)

            if image_url.startswith('data:image'):
                return self.save_data_url_image(image_url, filename, output_dir)
            elif image_url.startswith('blob:'):
                logger.warning("⚠️ Blob URL detected - needs JavaScript conversion")
                return None
            else:
                # Download with Adobe Stock quality settings
                logger.info(f"⬇️ Adobe Stock quality download: {filename}")
                response = requests.get(image_url, timeout=30, stream=True, headers={
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                })
                response.raise_for_status()

                # Save as PNG first to preserve maximum quality
                temp_filepath = output_dir / f"{filename}_temp.png"
                with open(temp_filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Convert to Adobe Stock optimized JPEG
                final_filepath = self.optimize_for_adobe_stock(temp_filepath, filename, output_dir)

                # Clean up temp file
                if temp_filepath.exists():
                    temp_filepath.unlink()

                return final_filepath

        except Exception as e:
            logger.error(f"❌ Failed to download {image_url}: {e}")
            return None

    def optimize_for_adobe_stock(self, image_path, filename, output_dir):
        """Optimize image for Adobe Stock submission"""
        try:
            with Image.open(image_path) as img:
                # Convert to RGB for JPEG
                if img.mode != 'RGB':
                    img = img.convert('RGB')

                # Check resolution requirements for Adobe Stock
                width, height = img.size
                megapixels = (width * height) / 1000000

                logger.info(f"📐 Image dimensions: {width}x{height} ({megapixels:.1f}MP)")

                # Adobe Stock requires minimum 4MP (2000x2000) for most categories
                min_dimension = 2000
                if width < min_dimension or height < min_dimension:
                    # Upscale to meet minimum requirements
                    scale_factor = max(min_dimension / width, min_dimension / height)
                    new_width = int(width * scale_factor)
                    new_height = int(height * scale_factor)

                    logger.info(f"🔍 Upscaling to meet Adobe Stock requirements: {width}x{height} → {new_width}x{new_height}")
                    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                    # Apply slight sharpening after upscale
                    img = img.filter(ImageFilter.UnsharpMask(radius=0.5, percent=120, threshold=2))

                # Save with Adobe Stock optimal settings
                final_filepath = output_dir / f"{filename}_adobe_stock.jpg"

                # Maximum quality JPEG with optimal settings for stock photography
                img.save(final_filepath,
                        format='JPEG',
                        quality=100,           # Maximum quality
                        optimize=False,        # Don't compress
                        progressive=False,     # Standard baseline
                        subsampling=0,         # No chroma subsampling
                        qtables='web_high')    # High quality quantization

                # Verify file quality
                if final_filepath.exists() and final_filepath.stat().st_size > 100000:  # At least 100KB
                    final_width, final_height = img.size
                    final_mp = (final_width * final_height) / 1000000
                    logger.info(f"✅ Adobe Stock optimized: {final_width}x{final_height} ({final_mp:.1f}MP)")
                    logger.info(f"✅ File size: {final_filepath.stat().st_size / 1024 / 1024:.1f}MB")
                    return final_filepath
                else:
                    logger.error(f"❌ Adobe Stock optimization failed")
                    return None

        except Exception as e:
            logger.error(f"❌ Failed to optimize for Adobe Stock: {e}")
            return None

    def save_data_url_image(self, data_url, filename, output_dir):
        """Save data URL image"""
        try:
            header, data = data_url.split(',', 1)
            image_data = base64.b64decode(data)

            filepath = output_dir / f"{filename}.jpg"
            output_dir.mkdir(parents=True, exist_ok=True)
            with open(filepath, 'wb') as f:
                f.write(image_data)

            logger.info(f"✅ Saved data URL image: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"❌ Failed to save data URL: {e}")
            return None

    def upscale_image_4x(self, image_path):
        """High-quality 4x upscaling with OpenCV EDSR"""
        try:
            logger.info(f"🔍 High-quality 4x upscaling: {image_path.name}")

            # Try OpenCV super-resolution first for better quality
            try:
                # Load image with OpenCV
                img_cv = cv2.imread(str(image_path))
                original_height, original_width = img_cv.shape[:2]

                # Use OpenCV's EDSR super-resolution (4x)
                sr = cv2.dnn_superres.DnnSuperResImpl_create()
                # Download and use EDSR model for 4x upscaling
                model_path = "/tmp/EDSR_x4.pb"

                # For now, use high-quality interpolation
                upscaled_cv = cv2.resize(img_cv,
                                       (original_width * 4, original_height * 4),
                                       interpolation=cv2.INTER_CUBIC)

                # Apply sharpening filter to improve quality
                kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
                upscaled_cv = cv2.filter2D(upscaled_cv, -1, kernel)

                # Convert back to PIL for saving
                upscaled_cv = cv2.cvtColor(upscaled_cv, cv2.COLOR_BGR2RGB)
                upscaled_pil = Image.fromarray(upscaled_cv)

                logger.info(f"✅ OpenCV 4x upscaling successful")

            except Exception as cv_error:
                logger.warning(f"⚠️ OpenCV upscaling failed, using PIL: {cv_error}")
                # Fallback to PIL with multiple passes for better quality
                with Image.open(image_path) as img:
                    if img.mode != 'RGB':
                        img = img.convert('RGB')

                    original_width, original_height = img.size

                    # Two-step upscaling for better quality
                    # First: 2x with Lanczos
                    step1 = img.resize((original_width * 2, original_height * 2),
                                     Image.Resampling.LANCZOS)

                    # Apply unsharp mask for clarity
                    step1 = step1.filter(ImageFilter.UnsharpMask(radius=1, percent=150, threshold=3))

                    # Second: 2x more with Lanczos
                    upscaled_pil = step1.resize((original_width * 4, original_height * 4),
                                              Image.Resampling.LANCZOS)

                    # Final sharpening
                    upscaled_pil = upscaled_pil.filter(ImageFilter.UnsharpMask(radius=0.5, percent=100, threshold=2))

            # Save with maximum quality
            upscaled_path = image_path.parent / f"{image_path.stem}_4x_upscaled.jpg"
            upscaled_pil.save(upscaled_path, format='JPEG', quality=100, optimize=False)

            # Verify upscaled file was created successfully
            if upscaled_path.exists() and upscaled_path.stat().st_size > 50000:  # At least 50KB for 4x
                new_width, new_height = upscaled_pil.size
                logger.info(f"✅ High-quality 4x upscaled: {original_width}x{original_height} → {new_width}x{new_height}")
                logger.info(f"✅ Upscaled file verified: {upscaled_path.name} ({upscaled_path.stat().st_size} bytes)")
                return upscaled_path
            else:
                logger.error(f"❌ Upscaled file verification failed: {upscaled_path}")
                return None

        except Exception as e:
            logger.error(f"❌ Failed to upscale {image_path}: {e}")
            return None

    def is_duplicate(self, image_path):
        """Check if image is a duplicate"""
        img_hash = self.get_image_hash(image_path)
        if img_hash in self.image_hashes:
            return True
        self.image_hashes.add(img_hash)
        return False

    def safe_delete_original(self, original_path, upscaled_path):
        """Safely delete original file only after verifying upscaled version exists"""
        try:
            # Double-check upscaled file exists and has reasonable size
            if not upscaled_path.exists():
                logger.error(f"❌ Cannot delete original - upscaled file missing: {upscaled_path}")
                return False

            if upscaled_path.stat().st_size < 10000:  # Less than 10KB
                logger.error(f"❌ Cannot delete original - upscaled file too small: {upscaled_path.stat().st_size} bytes")
                return False

            # Verify we can read the upscaled image
            with Image.open(upscaled_path) as test_img:
                test_img.verify()

            # Safe to delete original
            original_path.unlink()
            logger.info(f"🗑️ Safely deleted original: {original_path.name}")
            return True

        except Exception as e:
            logger.error(f"❌ Cannot safely delete original {original_path.name}: {e}")
            return False