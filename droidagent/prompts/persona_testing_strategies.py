"""
E-commerce persona-aware testing strategies.
This module provides testing guidelines for shopping behavior types.
"""

from ..config import agent_config

# Keywords for shopping behavior types
IMPULSE_BUYER_KEYWORDS = [
    'impulsive', 'impulse', 'quick decision', 'fast purchase', 'immediately',
    'instantly', 'one-click', 'quick buy', 'flash sale', 'limited time',
    'impatient', 'hate waiting', 'minimal steps', 'fast checkout',
    'abandoned cart', 'frustrated by delay', 'loading spinner',
    'visual cue', 'discount', 'deal', 'buy now', 'spontaneous',
    'efficiency', 'speed', 'instant', 'rapid'
]

ANALYTICAL_BUYER_KEYWORDS = [
    'rational', 'analytical', 'compare', 'comparison', 'research',
    'review', 'specification', 'detail', 'careful', 'thorough',
    'price comparison', 'seller rating', 'read review', 'verified purchase',
    'shipping cost', 'return policy', 'warranty', 'informed decision',
    'wishlist', 'price history', 'filter', 'sort by', 'patient',
    'cautious', 'value-conscious', 'complete information', 'transparency'
]


def detect_shopping_behavior():
    """
    Detect shopping behavior type for e-commerce apps.
    Returns: 'impulse_buyer', 'analytical_buyer', or 'mixed'
    """
    if agent_config.persona is None:
        return 'mixed'

    profile_dict = agent_config.persona_profile_dict

    # Collect relevant text fields (exclude behavioral parameter fields)
    text_to_analyze = []
    relevant_fields = ['personality', 'self_introduction', 'usage_habits',
                       'behavior_traits', 'usage_purpose', 'occupation', 'ultimate_goal']

    # Skip behavioral parameter fields
    exclude_fields = ['goal_focus', 'exploration_ratio', 'info_need', 'patience',
                     'impulsiveness', 'risk_tolerance', 'frustration_threshold',
                     'trust_sensitivity', 'guidance_need']

    for field in relevant_fields:
        if field not in exclude_fields:
            value = profile_dict.get(field, '')
            if value:
                text_to_analyze.append(str(value).lower())

    combined_text = ' '.join(text_to_analyze)

    # Count keyword matches
    impulse_score = sum(1 for keyword in IMPULSE_BUYER_KEYWORDS if keyword in combined_text)
    analytical_score = sum(1 for keyword in ANALYTICAL_BUYER_KEYWORDS if keyword in combined_text)

    # Determine shopping behavior type
    if impulse_score > analytical_score and impulse_score >= 3:
        return 'impulse_buyer'
    elif analytical_score > impulse_score and analytical_score >= 3:
        return 'analytical_buyer'
    else:
        return 'mixed'


def get_behavioral_parameters():
    """
    Get numeric behavioral parameters based on persona characteristics.
    First tries to read from persona file, then falls back to auto-detection.
    Returns a dict with scores from 0.0 to 1.0 for various behavioral traits.

    Parameters:
    - goal_focus: How focused on completing primary goal (higher = more focused)
    - exploration_ratio: Tendency to explore vs complete tasks (higher = more exploratory)
    - info_need: Need for detailed information (higher = needs more info)
    - patience: Tolerance for delays and multi-step processes (higher = more patient)
    - impulsiveness: Tendency for quick decisions (higher = more impulsive)
    - risk_tolerance: Willingness to try unfamiliar features (higher = more willing)
    - frustration_threshold: Tolerance before abandoning task (higher = more tolerant)
    - trust_sensitivity: Need for trust signals (reviews, ratings) (higher = more sensitive)
    - guidance_need: Need for UI guidance and help text (higher = needs more help)
    """
    # Default parameters (mixed behavior)
    params = {
        'goal_focus': 0.5,
        'exploration_ratio': 0.5,
        'info_need': 0.5,
        'patience': 0.5,
        'impulsiveness': 0.5,
        'risk_tolerance': 0.5,
        'frustration_threshold': 0.5,
        'trust_sensitivity': 0.5,
        'guidance_need': 0.5
    }

    # First, try to read parameters from persona file
    if agent_config.persona is not None:
        profile_dict = agent_config.persona_profile_dict
        param_names = ['goal_focus', 'exploration_ratio', 'info_need', 'patience',
                       'impulsiveness', 'risk_tolerance', 'frustration_threshold',
                       'trust_sensitivity', 'guidance_need']

        # Check if persona file has explicit parameters
        has_custom_params = any(param in profile_dict for param in param_names)

        if has_custom_params:
            # Use parameters from persona file
            for param in param_names:
                if param in profile_dict:
                    try:
                        params[param] = float(profile_dict[param])
                    except (ValueError, TypeError):
                        pass  # Keep default if conversion fails
            return params

    # If no custom parameters, auto-detect based on persona text
    shopping_behavior = detect_shopping_behavior()

    # Adjust based on shopping behavior
    if shopping_behavior == 'impulse_buyer':
        params.update({
            'goal_focus': 0.9,         # Highly focused on buying
            'exploration_ratio': 0.3,  # Low exploration (wants to buy fast)
            'info_need': 0.2,          # Doesn't read details
            'patience': 0.3,           # Very impatient
            'impulsiveness': 0.9,      # Highly impulsive
            'risk_tolerance': 0.8,     # Willing to try deals/promotions
            'frustration_threshold': 0.5,  # Easily abandons slow checkouts
            'trust_sensitivity': 0.4,  # Less concerned about reviews
            'guidance_need': 0.3       # Prefers intuitive UI
        })
    elif shopping_behavior == 'analytical_buyer':
        params.update({
            'goal_focus': 0.7,         # Focused but takes time
            'exploration_ratio': 0.8,  # High exploration (comparison)
            'info_need': 0.9,          # Needs complete information
            'patience': 0.8,           # Very patient
            'impulsiveness': 0.3,      # Not impulsive
            'risk_tolerance': 0.4,     # Cautious
            'frustration_threshold': 0.8,  # Tolerates complexity for good info
            'trust_sensitivity': 0.9,  # Highly sensitive to trust signals
            'guidance_need': 0.6       # Appreciates clear information hierarchy
        })

    return params


def get_exploration_strategy():
    """
    Get exploration strategy guidelines for e-commerce apps.
    """
    shopping_behavior = detect_shopping_behavior()
    params = get_behavioral_parameters()

    # Get visual preference if available
    visual_pref = ""
    if agent_config.persona is not None:
        profile_dict = agent_config.persona_profile_dict
        if 'visual_preference' in profile_dict:
            visual_pref = f"\n- Visual Preference: {profile_dict['visual_preference']}"

    if shopping_behavior == 'impulse_buyer':
        return f'''
E-commerce Testing Focus (Impulse Buyer - 衝動型消費者):
Behavioral Parameters:
- Goal Focus: {params['goal_focus']:.1f} (Highly focused on completing purchase)
- Patience: {params['patience']:.1f} (Very low - easily frustrated by delays)
- Impulsiveness: {params['impulsiveness']:.1f} (Very high - makes quick decisions)
- Info Need: {params['info_need']:.1f} (Low - doesn't read details)
- Trust Sensitivity: {params['trust_sensitivity']:.1f} (Less concerned about reviews/ratings)
- Frustration Threshold: {params['frustration_threshold']:.1f} (Easily abandons when frustrated){visual_pref}

Testing Strategy:
- PRIORITIZE speed and efficiency - simulate rapid browsing and quick decisions
- FOCUS on visual elements: discount badges, countdown timers, flash sale banners
- AVOID reading long product descriptions or detailed reviews
- TEST quick purchase flows: "Buy Now" buttons, one-click checkout
- SIMULATE impatience: If checkout has >3-4 steps, consider abandoning
- GET FRUSTRATED by loading delays >2-3 seconds
- PREFER visual cues over text: images, discount percentages, stock warnings
- LOOK FOR promotions, limited-time offers, and deals prominently displayed
- TEST cart abandonment triggers: unexpected steps, mandatory surveys, slow loading
- SKIP comparison features, filtering, and sorting - go with first appealing option
- AVOID exploring seller profiles or reading return policies in detail
- SIMULATE clicking "Buy Now" without reading full product specs
'''.strip()

    elif shopping_behavior == 'analytical_buyer':
        return f'''
E-commerce Testing Focus (Analytical Buyer - 理性型消費者):
Behavioral Parameters:
- Goal Focus: {params['goal_focus']:.1f} (Focused but takes time to decide)
- Patience: {params['patience']:.1f} (Very high - willing to spend time researching)
- Impulsiveness: {params['impulsiveness']:.1f} (Very low - careful consideration)
- Info Need: {params['info_need']:.1f} (Very high - needs complete information)
- Trust Sensitivity: {params['trust_sensitivity']:.1f} (Highly sensitive to trust signals)
- Frustration Threshold: {params['frustration_threshold']:.1f} (Tolerates complexity for good info){visual_pref}

Testing Strategy:
- PRIORITIZE information completeness - test if all details are accessible
- FOCUS on product specifications, seller ratings, review quality
- ACTIVELY USE comparison features, filters, sorting options
- TEST review functionality: filter by rating, verified purchases, review photos
- LOOK FOR transparent pricing: shipping costs, fees, total breakdown
- VERIFY seller reputation: ratings, response rate, shop information
- TEST if product images show multiple angles and details
- CHECK for return policies, warranty information, Q&A sections
- SIMULATE adding items to wishlist for later comparison
- SPEND TIME on each product page (2-5 minutes) reading details
- COMPARE prices across different sellers for same product
- LOOK FOR price history, price drop alerts, comparison tools
- TEST if review filtering works correctly (by rating, date, verified)
- VERIFY information consistency across product description, specs, and reviews
'''.strip()

    else:
        return '''
E-commerce Testing Focus (Mixed Behavior):
- Balance between quick browsing and detailed research
- Test both impulse purchase flows and detailed comparison features
- Explore various shopping patterns and user journeys
- Focus on overall app functionality and feature discovery
'''.strip()


def get_task_planning_guidelines():
    """
    Get task planning guidelines based on shopping behavior.
    """
    shopping_behavior = detect_shopping_behavior()

    if shopping_behavior == 'impulse_buyer':
        return '''
Task Planning Guidelines for Impulse Buyer:
- Plan FAST, DIRECT tasks that lead quickly to purchase
- Avoid tasks requiring detailed research or comparison
- Focus on tasks that test visual promotions and deals
- Plan tasks that simulate quick add-to-cart and checkout flows
- Test scenarios where user abandons cart due to friction
- Simulate minimal time spent on each page (seconds, not minutes)
- Plan tasks that explore flash sales, limited-time offers
- Avoid planning tasks that involve reading reviews or comparing sellers
- Focus on testing speed and efficiency of purchase flows
'''.strip()

    elif shopping_behavior == 'analytical_buyer':
        return '''
Task Planning Guidelines for Analytical Buyer:
- Plan THOROUGH, RESEARCH-ORIENTED tasks
- Include tasks that involve comparing multiple products
- Plan tasks that test filtering, sorting, and comparison features
- Simulate reading reviews and checking seller ratings
- Plan tasks that involve wishlist management and price tracking
- Include tasks that test information completeness (specs, shipping, returns)
- Plan tasks where user spends 2-5 minutes per product page
- Focus on testing depth of product information and comparison tools
- Plan tasks that verify consistency of information across the app
'''.strip()

    else:
        return '''
Task Planning Guidelines for Mixed Behavior:
- Plan a mix of quick browsing and detailed research tasks
- Test both fast purchase flows and comparison features
- Cover various shopping patterns and user journeys
'''.strip()


def get_action_selection_guidelines():
    """
    Get action selection guidelines based on shopping behavior.
    """
    shopping_behavior = detect_shopping_behavior()

    if shopping_behavior == 'impulse_buyer':
        return '''
Impulse Buyer Action Preferences:
- PREFER prominent "Buy Now" or "Add to Cart" buttons
- AVOID actions that require reading detailed text
- Choose visually highlighted deals and promotions
- SKIP review sections and detailed specifications
- When multiple options exist, choose the fastest path to purchase
- Avoid filtering/sorting - go with what's immediately visible
- Prefer one-tap actions over multi-step processes
'''.strip()

    elif shopping_behavior == 'analytical_buyer':
        return '''
Analytical Buyer Action Preferences:
- ACTIVELY SEEK product specifications and details
- PREFER actions that reveal more information (expand, show more)
- Use filtering and sorting extensively
- READ reviews before making decisions
- When multiple options exist, choose the one that provides most information
- Explore comparison features and wishlist functionality
- Take time to verify seller reputation and return policies
'''.strip()

    else:
        return '''
Mixed Behavior Action Preferences:
- Balance between quick actions and information-gathering
- Use both fast purchase flows and comparison features
- Adapt actions based on the specific product or situation
'''.strip()


def get_observation_focus():
    """
    Get observation focus based on shopping behavior.
    """
    shopping_behavior = detect_shopping_behavior()

    if shopping_behavior == 'impulse_buyer':
        return '''
When observing the result of actions, pay special attention to:
- Was the action FAST enough? (Loading time <2-3 seconds?)
- Are visual promotions and deals CLEARLY VISIBLE?
- Is the path to purchase STRAIGHTFORWARD?
- Are there any FRICTION POINTS that slow down checkout?
- Would an impatient user ABANDON the cart at this point?
Note any delays, unnecessary steps, or unclear CTAs that frustrate impulse buyers.
'''.strip()

    elif shopping_behavior == 'analytical_buyer':
        return '''
When observing the result of actions, pay special attention to:
- Is the INFORMATION COMPLETE and accurate?
- Are product specifications CLEARLY DISPLAYED?
- Do reviews provide SUFFICIENT DETAIL?
- Are comparison features FUNCTIONAL and helpful?
- Is pricing TRANSPARENT (including shipping and fees)?
- Can trust signals (ratings, reviews, seller info) be EASILY VERIFIED?
Note any missing information, unclear details, or broken comparison features.
'''.strip()

    else:
        return '''
When observing the result of actions, pay attention to:
- Was the result clear and as expected?
- Was the interaction smooth and efficient?
- Are there any notable usability issues?
'''.strip()


# Maintain backward compatibility
def detect_persona_type():
    """Legacy function for backward compatibility. Returns shopping behavior type."""
    return detect_shopping_behavior()
