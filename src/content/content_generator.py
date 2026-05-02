"""
AI Content Generation System
Handles multi-platform content production for marketing and e-commerce.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Callable
import random

from ..core.model_router import ModelRouter, ModelTier


class ContentType(Enum):
    """Types of content that can be generated."""
    PRODUCT_TITLE = auto()
    SELLING_POINTS = auto()
    SEO_DESCRIPTION = auto()
    SHORT_VIDEO_SCRIPT = auto()
    AD_COPY = auto()
    EMAIL_MARKETING = auto()
    BLOG_POST = auto()
    SOCIAL_MEDIA_POST = auto()


class Platform(Enum):
    """Target platforms for content."""
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    SHOPEE = "shopee"
    AMAZON = "amazon"
    YOUTUBE = "youtube"
    DISCORD = "discord"
    GENERAL = "general"


@dataclass
class ContentTemplate:
    """Template for content generation."""
    name: str
    content_type: ContentType
    platforms: List[Platform]
    template: str
    max_length: int
    required_fields: List[str]
    optional_fields: List[str] = field(default_factory=list)


@dataclass
class GeneratedContent:
    """Result of content generation."""
    content_type: ContentType
    platform: Platform
    content: str
    title: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    alternatives: List[str] = field(default_factory=list)
    generated_at: datetime = field(default_factory=datetime.now)


class ContentGenerator:
    """
    AI-powered content generation system.
    
    Capabilities:
    - Product title optimization
    - Selling points extraction
    - SEO description generation
    - Short video script writing
    - Ad copy A/B testing variants
    - Multi-platform content adaptation
    """

    def __init__(
        self,
        model_router: ModelRouter,
        config: Optional[Dict[str, Any]] = None,
    ):
        self.model_router = model_router
        self.config = config or {}

        # Content templates
        self._templates = self._load_templates()

        # Platform constraints
        self._platform_constraints = {
            Platform.TIKTOK: {"max_length": 2200, "hashtags_max": 5, "tone": "casual"},
            Platform.INSTAGRAM: {"max_length": 2200, "hashtags_max": 30, "tone": "visual"},
            Platform.TWITTER: {"max_length": 280, "hashtags_max": 3, "tone": "concise"},
            Platform.SHOPEE: {"max_length": 3000, "tone": "sales"},
            Platform.AMAZON: {"max_length": 2000, "tone": "professional"},
            Platform.YOUTUBE: {"max_length": 5000, "tone": "engaging"},
            Platform.DISCORD: {"max_length": 2000, "tone": "community"},
        }

        # A/B test variants storage
        self._ab_test_history: Dict[str, List[GeneratedContent]] = {}

    def _load_templates(self) -> Dict[str, ContentTemplate]:
        """Load content generation templates."""
        return {
            "product_title_shopee": ContentTemplate(
                name="Shopee Product Title",
                content_type=ContentType.PRODUCT_TITLE,
                platforms=[Platform.SHOPEE],
                template="[热销/新品] {product_name} {key_features} {benefit} {size/spec}",
                max_length=120,
                required_fields=["product_name", "key_features"],
                optional_fields=["benefit", "size", "spec", "target_audience"],
            ),
            "product_title_amazon": ContentTemplate(
                name="Amazon Product Title",
                content_type=ContentType.PRODUCT_TITLE,
                platforms=[Platform.AMAZON],
                template="{brand} {product_name} - {key_feature1}, {key_feature2} - {size}",
                max_length=200,
                required_fields=["brand", "product_name", "key_feature1", "size"],
                optional_fields=["key_feature2", "color", "material"],
            ),
            "seo_description": ContentTemplate(
                name="SEO Product Description",
                content_type=ContentType.SEO_DESCRIPTION,
                platforms=[Platform.GENERAL],
                template="""
{product_name} - {tagline}

{introduction}

Key Features:
{features}

Benefits:
{benefits}

Specifications:
{specifications}

{call_to_action}
""",
                max_length=2000,
                required_fields=["product_name", "tagline", "features"],
                optional_fields=["introduction", "benefits", "specifications", "call_to_action"],
            ),
            "tiktok_script": ContentTemplate(
                name="TikTok Video Script",
                content_type=ContentType.SHORT_VIDEO_SCRIPT,
                platforms=[Platform.TIKTOK],
                template="""
HOOK (0-3s): {hook}
PROBLEM (3-8s): {problem_statement}
SOLUTION (8-20s): {solution}
DEMONSTRATION (20-40s): {demo}
CTA (40-60s): {call_to_action}
""",
                max_length=1000,
                required_fields=["hook", "solution"],
                optional_fields=["problem_statement", "demo", "call_to_action"],
            ),
            "ad_copy": ContentTemplate(
                name="Ad Copy",
                content_type=ContentType.AD_COPY,
                platforms=[Platform.GENERAL],
                template="""
Headline: {headline}
Body: {body}
CTA: {cta}
""",
                max_length=500,
                required_fields=["headline", "body"],
                optional_fields=["cta", "urgency_element"],
            ),
        }

    async def generate_product_title(
        self,
        product_data: Dict[str, Any],
        platform: Platform,
        variants: int = 1,
    ) -> List[GeneratedContent]:
        """
        Generate optimized product titles.
        
        Args:
            product_data: Product information (name, features, etc.)
            platform: Target platform
            variants: Number of variants to generate
            
        Returns:
            List of generated titles
        """
        template_key = f"product_title_{platform.value}"
        template = self._templates.get(template_key)
        
        if not template:
            template = self._templates.get("product_title_shopee")

        results = []
        constraints = self._platform_constraints.get(platform, {})
        max_length = constraints.get("max_length", 120)

        for i in range(variants):
            # Generate title based on template
            title = self._fill_template(template.template, product_data, variant=i)
            
            # Optimize for platform
            title = self._optimize_for_platform(title, platform, max_length)
            
            # Generate alternatives
            alternatives = []
            if variants == 1:
                alternatives = [
                    self._optimize_for_platform(
                        self._fill_template(template.template, product_data, variant=v),
                        platform,
                        max_length,
                    )
                    for v in range(1, 4)
                ]

            content = GeneratedContent(
                content_type=ContentType.PRODUCT_TITLE,
                platform=platform,
                content=title,
                metadata={
                    "character_count": len(title),
                    "template_used": template.name,
                    "platform_optimized": True,
                },
                alternatives=alternatives,
            )
            results.append(content)

        return results

    async def generate_selling_points(
        self,
        product_data: Dict[str, Any],
        count: int = 5,
    ) -> GeneratedContent:
        """
        Extract and generate selling points.
        
        Args:
            product_data: Product information
            count: Number of selling points
            
        Returns:
            Generated selling points
        """
        features = product_data.get("features", [])
        benefits = product_data.get("benefits", [])
        
        # Combine and format selling points
        selling_points = []
        
        for i, feature in enumerate(features[:count]):
            benefit = benefits[i] if i < len(benefits) else "提升使用体验"
            point = f"✓ {feature} - {benefit}"
            selling_points.append(point)

        # Pad with generic points if needed
        while len(selling_points) < count:
            generic = [
                "✓ 高品质材料 - 经久耐用",
                "✓ 人体工学设计 - 舒适体验",
                "✓ 超值价格 - 性价比之选",
                "✓ 快速配送 - 及时到达",
                "✓ 专业客服 - 贴心服务",
            ]
            selling_points.append(generic[len(selling_points) % len(generic)])

        content = "\n".join(selling_points)

        return GeneratedContent(
            content_type=ContentType.SELLING_POINTS,
            platform=Platform.GENERAL,
            content=content,
            metadata={
                "point_count": len(selling_points),
                "source_features": len(features),
            },
        )

    async def generate_seo_description(
        self,
        product_data: Dict[str, Any],
        keywords: Optional[List[str]] = None,
    ) -> GeneratedContent:
        """
        Generate SEO-optimized product description.
        
        Args:
            product_data: Product information
            keywords: Target keywords for SEO
            
        Returns:
            SEO description
        """
        template = self._templates["seo_description"]
        
        # Fill template
        description = self._fill_template(template.template, product_data)
        
        # Inject keywords naturally
        if keywords:
            description = self._inject_keywords(description, keywords)

        return GeneratedContent(
            content_type=ContentType.SEO_DESCRIPTION,
            platform=Platform.GENERAL,
            content=description,
            metadata={
                "character_count": len(description),
                "keywords_injected": keywords or [],
                "estimated_read_time": len(description) // 200,
            },
        )

    async def generate_video_script(
        self,
        product_data: Dict[str, Any],
        platform: Platform,
        duration_seconds: int = 60,
    ) -> GeneratedContent:
        """
        Generate short video script.
        
        Args:
            product_data: Product information
            platform: Target platform (TikTok, YouTube Shorts, etc.)
            duration_seconds: Video duration
            
        Returns:
            Video script
        """
        template = self._templates["tiktok_script"]
        
        # Calculate segment timing
        segments = self._calculate_segments(duration_seconds)
        
        # Fill template with product data
        script_data = {
            "hook": self._generate_hook(product_data),
            "problem_statement": self._generate_problem_statement(product_data),
            "solution": self._generate_solution(product_data),
            "demo": self._generate_demo_description(product_data),
            "call_to_action": self._generate_cta(product_data, platform),
        }
        
        script = self._fill_template(template.template, script_data)
        
        # Add timing annotations
        timed_script = self._add_timing_annotations(script, segments)

        return GeneratedContent(
            content_type=ContentType.SHORT_VIDEO_SCRIPT,
            platform=platform,
            content=timed_script,
            title=f"{product_data.get('product_name', 'Product')} Video Script",
            metadata={
                "duration": duration_seconds,
                "segments": len(segments),
                "platform": platform.value,
            },
        )

    async def generate_ad_variants(
        self,
        product_data: Dict[str, Any],
        platform: Platform,
        variant_count: int = 3,
    ) -> List[GeneratedContent]:
        """
        Generate A/B test ad variants.
        
        Args:
            product_data: Product information
            platform: Target platform
            variant_count: Number of variants
            
        Returns:
            List of ad variants for A/B testing
        """
        variants = []
        angles = [
            {"focus": "benefit", "tone": "emotional"},
            {"focus": "feature", "tone": "factual"},
            {"focus": "urgency", "tone": "persuasive"},
            {"focus": "social_proof", "tone": "confident"},
        ]

        for i in range(min(variant_count, len(angles))):
            angle = angles[i]
            
            ad_data = {
                "headline": self._generate_headline(product_data, angle),
                "body": self._generate_ad_body(product_data, angle),
                "cta": self._generate_cta(product_data, platform),
            }
            
            template = self._templates["ad_copy"]
            ad_content = self._fill_template(template.template, ad_data)
            
            # Optimize for platform
            constraints = self._platform_constraints.get(platform, {})
            ad_content = self._optimize_for_platform(
                ad_content,
                platform,
                constraints.get("max_length", 500),
            )

            variant = GeneratedContent(
                content_type=ContentType.AD_COPY,
                platform=platform,
                content=ad_content,
                title=f"Variant {chr(65+i)}",  # A, B, C...
                metadata={
                    "angle": angle["focus"],
                    "tone": angle["tone"],
                    "character_count": len(ad_content),
                    "ab_test_id": f"ab_{datetime.now().strftime('%Y%m%d')}_{i}",
                },
            )
            variants.append(variant)

        # Store for tracking
        test_id = f"test_{datetime.now().isoformat()}"
        self._ab_test_history[test_id] = variants

        return variants

    async def adapt_for_platform(
        self,
        content: str,
        source_platform: Platform,
        target_platform: Platform,
    ) -> GeneratedContent:
        """
        Adapt content for different platforms.
        
        Args:
            content: Original content
            source_platform: Original platform
            target_platform: Target platform
            
        Returns:
            Adapted content
        """
        source_constraints = self._platform_constraints.get(source_platform, {})
        target_constraints = self._platform_constraints.get(target_platform, {})
        
        adapted = content
        
        # Adjust length
        target_max = target_constraints.get("max_length", 2000)
        if len(adapted) > target_max:
            adapted = adapted[:target_max-3] + "..."
        
        # Adjust tone (simplified)
        target_tone = target_constraints.get("tone", "neutral")
        if target_tone == "casual":
            adapted = self._make_casual(adapted)
        elif target_tone == "professional":
            adapted = self._make_professional(adapted)
        
        # Adjust hashtags
        adapted = self._adjust_hashtags(
            adapted,
            source_constraints.get("hashtags_max", 10),
            target_constraints.get("hashtags_max", 10),
        )

        return GeneratedContent(
            content_type=ContentType.SOCIAL_MEDIA_POST,
            platform=target_platform,
            content=adapted,
            metadata={
                "adapted_from": source_platform.value,
                "original_length": len(content),
                "adapted_length": len(adapted),
            },
        )

    def _fill_template(
        self,
        template: str,
        data: Dict[str, Any],
        variant: int = 0,
    ) -> str:
        """Fill template with data, applying variant variations."""
        result = template
        
        # Add variant-specific variations
        variant_modifiers = ["", "升级版", "精选", "专业版", "超值"]
        
        for key, value in data.items():
            placeholder = "{" + key + "}"
            if isinstance(value, list):
                # For lists, pick based on variant or join
                if variant < len(value):
                    val = value[variant]
                else:
                    val = value[0] if value else ""
            elif isinstance(value, str):
                val = value
                # Add variant modifier for certain fields
                if variant > 0 and key in ["product_name", "headline"]:
                    modifier = variant_modifiers[variant % len(variant_modifiers)]
                    val = f"{modifier}{val}" if modifier else val
            else:
                val = str(value) if value else ""
            
            result = result.replace(placeholder, val)
        
        # Clean up any remaining placeholders
        import re
        result = re.sub(r'\{[^}]+\}', '', result)
        
        return result.strip()

    def _optimize_for_platform(
        self,
        content: str,
        platform: Platform,
        max_length: int,
    ) -> str:
        """Optimize content for specific platform."""
        # Truncate if needed
        if len(content) > max_length:
            content = content[:max_length-3].rsplit(" ", 1)[0] + "..."
        
        # Platform-specific optimizations
        if platform == Platform.TIKTOK:
            # Add trending indicator
            content = content + " #fyp #viral #trending"
        elif platform == Platform.AMAZON:
            # Capitalize key words
            words = content.split()
            content = " ".join(w.capitalize() if len(w) > 3 else w for w in words)
        
        return content

    def _inject_keywords(self, content: str, keywords: List[str]) -> str:
        """Naturally inject SEO keywords."""
        # Simplified keyword injection
        for keyword in keywords[:3]:  # Limit to 3 keywords
            if keyword not in content.lower():
                # Add to first paragraph
                paragraphs = content.split("\n\n")
                if paragraphs:
                    paragraphs[0] = paragraphs[0] + f" (Featuring {keyword})"
                    content = "\n\n".join(paragraphs)
        return content

    def _calculate_segments(self, duration: int) -> List[Dict[str, int]]:
        """Calculate video segment timing."""
        return [
            {"name": "HOOK", "start": 0, "duration": min(3, duration // 10)},
            {"name": "PROBLEM", "start": 3, "duration": min(5, duration // 8)},
            {"name": "SOLUTION", "start": 8, "duration": min(12, duration // 4)},
            {"name": "DEMO", "start": 20, "duration": min(20, duration // 3)},
            {"name": "CTA", "start": duration - 10, "duration": 10},
        ]

    def _add_timing_annotations(self, script: str, segments: List[Dict[str, int]]) -> str:
        """Add timing annotations to script."""
        lines = script.strip().split("\n")
        annotated = []
        
        for i, line in enumerate(lines):
            if i < len(segments):
                seg = segments[i]
                annotated.append(f"[{seg['name']}: {seg['start']}s-{seg['start']+seg['duration']}s]")
            annotated.append(line)
        
        return "\n".join(annotated)

    def _generate_hook(self, product_data: Dict[str, Any]) -> str:
        """Generate attention-grabbing hook."""
        hooks = [
            f"Stop scrolling! You need to see this {product_data.get('category', 'product')}...",
            f"I wish I knew about this {product_data.get('product_name', 'item')} sooner!",
            "This changes EVERYTHING! 🔥",
            f"POV: You just found the best {product_data.get('category', 'thing')}",
        ]
        return random.choice(hooks)

    def _generate_problem_statement(self, product_data: Dict[str, Any]) -> str:
        """Generate problem statement."""
        problems = [
            f"Tired of {product_data.get('pain_point', 'dealing with old solutions')}?",
            "This used to be so frustrating...",
            "We've all been there...",
            f"Struggling with {product_data.get('problem', 'the old way')}?",
        ]
        return random.choice(problems)

    def _generate_solution(self, product_data: Dict[str, Any]) -> str:
        """Generate solution description."""
        return f"Enter {product_data.get('product_name', 'this solution')} - {product_data.get('key_benefit', 'the game changer')}"

    def _generate_demo_description(self, product_data: Dict[str, Any]) -> str:
        """Generate demo segment description."""
        return f"Watch as I {product_data.get('demo_action', 'show you how it works')} - notice the {product_data.get('key_feature', 'amazing feature')}"

    def _generate_cta(self, product_data: Dict[str, Any], platform: Platform) -> str:
        """Generate call-to-action."""
        ctas = [
            f"Link in bio to get yours! Use code SAVE10 for 10% off",
            "Tap to shop now! Limited stock available",
            "Comment 'INFO' for details!",
            f"DM us '{product_data.get('product_name', 'PRODUCT')}' for exclusive offer",
        ]
        return random.choice(ctas)

    def _generate_headline(self, product_data: Dict[str, Any], angle: Dict[str, str]) -> str:
        """Generate ad headline based on angle."""
        focus = angle["focus"]
        
        headlines = {
            "benefit": [
                f"Transform Your {product_data.get('category', 'Life')} Today",
                f"Experience the {product_data.get('key_benefit', 'Difference')}",
            ],
            "feature": [
                f"The {product_data.get('key_feature', 'Ultimate')} Solution",
                f"Introducing: {product_data.get('product_name', 'Game Changer')}",
            ],
            "urgency": [
                "Only 24 Hours Left!",
                "Flash Sale - Don't Miss Out!",
            ],
            "social_proof": [
                f"Join 10,000+ Happy {product_data.get('users', 'Customers')}",
                "Rated #1 by Experts",
            ],
        }
        
        return random.choice(headlines.get(focus, headlines["benefit"]))

    def _generate_ad_body(self, product_data: Dict[str, Any], angle: Dict[str, str]) -> str:
        """Generate ad body text."""
        focus = angle["focus"]
        
        bodies = {
            "benefit": f"Discover how {product_data.get('product_name', 'our product')} can help you {product_data.get('key_benefit', 'achieve your goals')}.",
            "feature": f"Featuring {product_data.get('key_feature', 'cutting-edge technology')}, {product_data.get('product_name', 'our solution')} delivers unmatched performance.",
            "urgency": f"For a limited time, get {product_data.get('discount', '20% off')} {product_data.get('product_name', 'today')}!",
            "social_proof": f"See why thousands choose {product_data.get('product_name', 'us')}. Rated 4.9/5 stars by verified users.",
        }
        
        return bodies.get(focus, bodies["benefit"])

    def _make_casual(self, text: str) -> str:
        """Make text more casual."""
        # Simplified transformation
        casual_replacements = {
            "purchase": "get",
            "acquire": "grab",
            "utilize": "use",
            "assistance": "help",
        }
        for formal, casual in casual_replacements.items():
            text = text.replace(formal, casual)
        return text

    def _make_professional(self, text: str) -> str:
        """Make text more professional."""
        # Add professional language
        return text.replace("!", ".").replace("😊", "").strip()

    def _adjust_hashtags(
        self,
        text: str,
        source_max: int,
        target_max: int,
    ) -> str:
        """Adjust hashtags for platform."""
        # Simplified hashtag adjustment
        import re
        hashtags = re.findall(r'#\w+', text)
        
        if len(hashtags) > target_max:
            # Remove excess hashtags
            text = re.sub(r'#\w+', '', text, count=len(hashtags) - target_max)
        
        return text.strip()

    async def batch_generate(
        self,
        products: List[Dict[str, Any]],
        content_types: List[ContentType],
        platforms: List[Platform],
    ) -> Dict[str, List[GeneratedContent]]:
        """
        Batch generate content for multiple products.
        
        Args:
            products: List of product data
            content_types: Types of content to generate
            platforms: Target platforms
            
        Returns:
            Dictionary mapping products to generated content
        """
        results = {}
        
        for i, product in enumerate(products):
            product_contents = []
            
            for content_type in content_types:
                for platform in platforms:
                    if content_type == ContentType.PRODUCT_TITLE:
                        contents = await self.generate_product_title(product, platform)
                        product_contents.extend(contents)
                    elif content_type == ContentType.SELLING_POINTS:
                        content = await self.generate_selling_points(product)
                        product_contents.append(content)
                    elif content_type == ContentType.SEO_DESCRIPTION:
                        content = await self.generate_seo_description(product)
                        product_contents.append(content)
                    elif content_type == ContentType.SHORT_VIDEO_SCRIPT:
                        content = await self.generate_video_script(product, platform)
                        product_contents.append(content)
                    elif content_type == ContentType.AD_COPY:
                        contents = await self.generate_ad_variants(product, platform, 2)
                        product_contents.extend(contents)
            
            results[f"product_{i+1}"] = product_contents
        
        return results
