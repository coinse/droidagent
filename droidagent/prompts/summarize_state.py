from ..config import agent_config
from ..app_state import AppState
from ..model import get_next_assistant_message, zip_messages
import difflib
from .persona_testing_strategies import get_observation_focus, detect_persona_type

MAX_RETRY = 1


def summarize_state_change(memory, prompt_recorder=None):
    old_state = AppState.previous_gui_state
    new_state = AppState.current_gui_state
    previous_action = memory.working_memory.previous_action

    diff_str = ''
    for line in difflib.unified_diff(old_state.describe_widgets_NL().splitlines(), new_state.describe_widgets_NL().splitlines(), fromfile=f'Previous ({old_state.activity})', tofile=f'Current ({new_state.activity})', lineterm=''):
        if line.startswith('@@'):
            continue
        diff_str += line + '\n'

    diff_str = diff_str.strip()

    if len(diff_str) == 0:
        if len(new_state.lost_messages) > 0:
            return f'''After the action, the following popup message(s) were shown and soon disappeared: {new_state.lost_messages}'''
        # return 'The screen is apparently the same as before the action.'
        return None

    system_message = f'''You are a helpful assistant who can interpret two consecutive Android GUI screens before and after a user's action and explain the result of the action to the user.'''

    user_messages = []
    assistant_messages = []

    popup_message = ''
    if len(new_state.lost_messages) > 0:
        popup_message = f'\nAfter the action, the following popup message(s) were shown and soon disappeared: {list(new_state.lost_messages)}'

    persona_type = detect_persona_type()

    # Add stock market specific observation guidelines
    stock_market_observation = ""
    if "stock" in agent_config.app_name.lower() or "三竹" in agent_config.app_name:
        if persona_type == 'beginner':
            stock_market_observation = '''
Stock Market App Observation (Beginner Focus):
- Pay attention to whether PRICE or COMPANY NAME information became visible or changed
- Note if any CHARTS or GRAPHS appeared that might be confusing
- Identify any FINANCIAL TERMS or JARGON that appeared without explanation
- Observe if any BUTTONS related to trading (buy/sell/order) became visible - these might make beginners nervous
- Note any POPUP WARNINGS or CONFIRMATION dialogs - are they clear and reassuring?
- Check if HELP/TUTORIAL features became accessible
'''
        elif persona_type == 'expert':
            stock_market_observation = '''
Stock Market App Observation (Expert Focus):
- Pay attention to REAL-TIME PRICE UPDATES and data refresh
- Note if TECHNICAL INDICATORS (KD, MACD, RSI, etc.) appeared or changed on charts
- Identify if CHART TIMEFRAME options became visible (1-min, 5-min, daily, etc.)
- Observe if QUICK ORDER features or TRADING SHORTCUTS appeared
- Note if WATCHLIST, PORTFOLIO, or ALERT features became accessible
- Check if ADVANCED SETTINGS or CUSTOMIZATION options appeared
- Observe ORDER BOOK, bid/ask spreads, or volume data visibility
'''
        else:
            stock_market_observation = '''
Stock Market App Observation:
- Pay attention to stock price information and chart displays
- Note trading-related features that appeared
- Observe any financial data or settings that became accessible
'''

    user_messages.append(f'''
Describe the result of the performed GUI action regarding the changes between previous and current screens.

Guidelines:
- To describe a widget, use only one important property of the widget.
- If previous action is expanding a collapsed widget or opening a navigation drawer, describe the widget that is expanded or opened.
- Do not judge fail/pass of the action.
- There is at least one difference between the previous and current screens. Do NOT say like "there is no visible change."

{get_observation_focus()}

{stock_market_observation}

- Performed GUI Action: {previous_action}

- Changes of widgets from the previous page to the current page:
"""
{diff_str}
"""{popup_message}

=== Below is the template for your answer ===
Action result summary: <Describe in 1~2 sentences.>
'''.strip())
    assistant_messages.append(get_next_assistant_message(system_message, user_messages, assistant_messages, model=agent_config.observer_model))

    state_change_summary = assistant_messages[-1].strip().removeprefix('Action result summary: ').strip()

    if prompt_recorder is not None:
        prompt_recorder.record(zip_messages(system_message, user_messages, assistant_messages), 'observe')

    return state_change_summary
