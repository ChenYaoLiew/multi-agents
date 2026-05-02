"""
Example: AI Content Production System
Demonstrates automated content generation for e-commerce and marketing.
"""

import asyncio

import sys
sys.path.insert(0, "src")

from src.content.content_generator import ContentGenerator, ContentType, Platform
from src.core.model_router import ModelRouter, TokenTracker


async def main():
    """Run the content production demo."""
    print("=" * 70)
    print("AI Content Production System Demo")
    print("=" * 70)
    print()

    # Initialize components
    print("[System] Initializing content generation system...")
    
    token_tracker = TokenTracker(daily_budget=50.0)
    model_router = ModelRouter(token_tracker)
    content_gen = ContentGenerator(model_router)
    
    print("[System] System ready!")
    print()

    # Sample product data
    product = {
        "product_name": "游戏手柄 Pro X1",
        "category": "游戏配件",
        "brand": "GameMaster",
        "key_features": [
            "人体工学设计，长时间游戏不疲劳",
            "可自定义按键映射",
            "无线连接，延迟低于1ms",
            "40小时超长续航",
            "支持PC/主机/手机多平台",
        ],
        "benefits": [
            "提升游戏操作精准度",
            "减少手部疲劳",
            "即插即用无需设置",
            "一次充电玩一周",
        ],
        "specifications": {
            "重量": "280g",
            "连接": "2.4G无线 + 蓝牙5.0",
            "续航": "40小时",
            "兼容": "Windows/Mac/PS5/Switch/iOS/Android",
        },
        "price": "¥399",
        "target_audience": "游戏玩家",
        "pain_point": "手柄延迟高、续航短、手感差",
        "key_benefit": "专业级游戏体验",
        "demo_action": "展示精准射击和连招",
    }

    print("-" * 70)
    print("[Product] Input Data")
    print("-" * 70)
    print(f"Name: {product['product_name']}")
    print(f"Brand: {product['brand']}")
    print(f"Category: {product['category']}")
    print(f"Price: {product['price']}")
    print()

    # 1. Generate Product Titles
    print("=" * 70)
    print("1. PRODUCT TITLE GENERATION")
    print("=" * 70)
    print()

    for platform in [Platform.SHOPEE, Platform.AMAZON]:
        print(f"[Platform: {platform.value.upper()}]")
        titles = await content_gen.generate_product_title(product, platform, variants=3)
        
        for i, title in enumerate(titles, 1):
            print(f"\n  Variant {i}:")
            print(f"    {title.content}")
            print(f"    Length: {title.metadata['character_count']} chars")
            
            if title.alternatives:
                print(f"    Alternatives:")
                for alt in title.alternatives[:2]:
                    print(f"      • {alt[:60]}...")
        print()

    # 2. Generate Selling Points
    print("=" * 70)
    print("2. SELLING POINTS EXTRACTION")
    print("=" * 70)
    print()

    selling_points = await content_gen.generate_selling_points(product, count=5)
    print("[Generated Selling Points]")
    print(selling_points.content)
    print()

    # 3. Generate SEO Description
    print("=" * 70)
    print("3. SEO DESCRIPTION")
    print("=" * 70)
    print()

    seo_keywords = ["游戏手柄", "无线手柄", "PC手柄", "电竞装备"]
    seo_desc = await content_gen.generate_seo_description(product, seo_keywords)
    
    print("[SEO Description]")
    print(seo_desc.content[:500] + "...")
    print(f"\nLength: {seo_desc.metadata['character_count']} characters")
    print(f"Keywords: {', '.join(seo_desc.metadata['keywords_injected'])}")
    print()

    # 4. Generate Video Script
    print("=" * 70)
    print("4. SHORT VIDEO SCRIPT")
    print("=" * 70)
    print()

    video_script = await content_gen.generate_video_script(
        product,
        Platform.TIKTOK,
        duration_seconds=60,
    )
    
    print(f"[Platform: TikTok | Duration: 60s]")
    print(f"Title: {video_script.title}")
    print()
    print(video_script.content)
    print()

    # 5. Generate Ad Variants (A/B Test)
    print("=" * 70)
    print("5. AD COPY VARIANTS (A/B TESTING)")
    print("=" * 70)
    print()

    ad_variants = await content_gen.generate_ad_variants(
        product,
        Platform.FACEBOOK,
        variant_count=3,
    )

    for variant in ad_variants:
        print(f"[{variant.title}] - Angle: {variant.metadata['angle']}")
        print(f"Tone: {variant.metadata['tone']}")
        print()
        print(variant.content)
        print()
        print(f"Characters: {variant.metadata['character_count']}")
        print(f"A/B Test ID: {variant.metadata['ab_test_id']}")
        print("-" * 50)
        print()

    # 6. Cross-Platform Adaptation
    print("=" * 70)
    print("6. CROSS-PLATFORM CONTENT ADAPTATION")
    print("=" * 70)
    print()

    original_content = (
        "🔥 新品上市！GameMaster Pro X1 游戏手柄 - "
        "专业级电竞体验！40小时续航，1ms超低延迟，"
        "人体工学设计。现在购买立减50元！"
        "#游戏手柄 #电竞装备 #新品上市"
    )

    print("[Original Content]")
    print(original_content)
    print(f"Length: {len(original_content)} characters")
    print()

    for target_platform in [Platform.TIKTOK, Platform.TWITTER]:
        adapted = await content_gen.adapt_for_platform(
            original_content,
            Platform.INSTAGRAM,
            target_platform,
        )
        
        print(f"[Adapted for {target_platform.value.upper()}]")
        print(adapted.content)
        print(f"Length: {adapted.metadata['adapted_length']} characters")
        print(f"From: {adapted.metadata['adapted_from']}")
        print()

    # 7. Batch Generation
    print("=" * 70)
    print("7. BATCH CONTENT GENERATION")
    print("=" * 70)
    print()

    products = [
        {
            "product_name": "机械键盘 RGB",
            "key_features": ["Cherry轴体", "RGB背光", "全键无冲"],
            "benefits": ["精准触发", "炫酷灯效"],
        },
        {
            "product_name": "游戏耳机 7.1",
            "key_features": ["虚拟7.1声道", "降噪麦克风", "舒适耳罩"],
            "benefits": ["听声辨位", "清晰通话"],
        },
    ]

    batch_results = await content_gen.batch_generate(
        products,
        [ContentType.PRODUCT_TITLE, ContentType.SELLING_POINTS],
        [Platform.SHOPEE],
    )

    for product_key, contents in batch_results.items():
        print(f"[{product_key}]")
        for content in contents:
            print(f"  {content.content_type.name}: {content.content[:50]}...")
        print()

    # Show final stats
    print("=" * 70)
    print("[System] Final Statistics")
    print("=" * 70)
    
    stats = await token_tracker.get_stats()
    print(f"\nTotal Content Pieces Generated: ~20")
    print(f"Platforms Covered: 5+")
    print(f"Total Cost: ${stats['total_cost']:.4f}")
    print(f"Daily Budget: ${stats['daily_budget']:.2f}")
    print(f"Budget Used: {(stats['daily_usage'] / stats['daily_budget'] * 100):.1f}%")

    print()
    print("=" * 70)
    print("Content Production Demo Completed!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
