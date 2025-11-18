from ..config import agent_config
from ..app_state import AppState
from ..model import get_next_assistant_message, zip_messages
from ..functions.possible_actions import *
from ..utils.stringutil import *
from .act import prompt_text_input, initialize_possible_actions
from .persona_testing_strategies import get_exploration_strategy, get_task_planning_guidelines

QUERY_COUNT = 3

"""
1. 基於persona的探索與自訂測試目標
"""
def prompt_new_task(memory, prompt_recorder=None):
    # TODO: 參考空間記憶 - 當前在哪個頁面？頁面上有哪些元件？
    # TODO: 參考時間記憶 - 到目前為止有哪些值得記住的任務？
    unvisited_pages = list(set(AppState.activities) - set(AppState.visited_activities.keys()))

    system_message = f'''
You are a helpful task planner for using an Android mobile application named {agent_config.app_name}. You are planning for a person named "{agent_config.persona_name}" with the following profile:
{agent_config.persona_profile}

{agent_config.persona_name}'s ultimate goal is to {agent_config.ultimate_goal}.

- Currently, {agent_config.persona_name} is on the {AppState.current_gui_state.activity} page.
- Previously visited pages: {remove_quotes(json.dumps(AppState.visited_activities))}

{agent_config.persona_name} is not familiar with the app and does not fully know how to navigate to each page and what {agent_config.persona_name} can do on each page.
To effectively explore the app for their goal, {agent_config.persona_name} needs a new task that aligns with the following desirable properties:
- (Realism) Plan ONE COMPLETE workflow that {agent_config.persona_name} would naturally do. Include concrete details. Do NOT plan vague tasks like "Navigate to X" or "Explore X".
- (Importance) Prioritize tasks matching {agent_config.persona_name}'s typical usage patterns from their natural_behaviors. Focus on completing FULL workflows, not exploring individual widgets. Each task should be independently meaningful.
- (Motivation) Ground the task in {agent_config.persona_name}'s realistic motivation. Why would this persona do this task right now? What is their actual goal? Task should read like: "Record lunch expense because {agent_config.persona_name} eats out daily" rather than "Click category X".
- (Completion) Plan for the ENTIRE workflow to finish in one task. If a workflow was incomplete in previous attempts, MUST complete it now. Do NOT split one workflow into multiple tasks, and do NOT repeat identical workflows.

PERSONA-SPECIFIC TESTING STRATEGY:
{get_exploration_strategy()}

{get_task_planning_guidelines()}
'''.strip()

    assistant_messages = []

    # 提取之前嘗試過的任務摘要，以避免重複
    task_history = memory.task_memory.retrieve_task_history()
    attempted_tasks = []
    for line in task_history.split('\n'):
        if 'attempted task:' in line.lower() or 'task:' in line:
            # 提取任務描述
            if ':' in line:
                task_desc = line.split(':', 1)[1].strip()
                if len(task_desc) > 10:  # 過濾掉太短的描述
                    attempted_tasks.append(task_desc)

    # 建立已嘗試任務的摘要
    if attempted_tasks:
        attempted_summary = "\n".join([f"- {task}" for task in attempted_tasks[-5:]])  # 最近5個任務
    else:
        attempted_summary = "(No tasks attempted yet)"

    # 給planner的使用者訊息集合
    user_messages = [f'''
Plan {agent_config.persona_name}'s next task based on the following information.

IMPORTANT - Previously Attempted Tasks (DO NOT REPEAT):
===
{attempted_summary}
===
CRITICAL: Do NOT plan tasks that are identical or highly similar to the above list. If previous tasks failed repeatedly (e.g., 3+ similar tasks about managing watchlist), DO NOT try the same approach again. Instead, explore DIFFERENT features or workflows.

{agent_config.persona_name}'s prior knowledge and history of previous tasks so far (listed in chronological order):
===
{memory.task_memory.retrieve_task_history()}
===

{agent_config.persona_name}'s learnt knowledge from previous tasks (which may be relevant to the current context):
===
{memory.task_memory.retrieve_task_reflections(AppState.current_gui_state)}
===

Current page (organized in a hierarchical structure):
```json
{AppState.current_gui_state.describe_screen_w_memory(memory, prompt_recorder=prompt_recorder)}
```
Note that `num_prev_actions` means the number of times the widget has been interacted with during the previous tasks. If `num_prev_actions` property is not included in the widget dictionary, {agent_config.persona_name} has never performed any action on the widget yet.

{agent_config.persona_name} can perform the following types of actions:
- Scroll on a scrollable widget
- Touch on a clickable widget
- Long touch on a long-clickable widget
- Fill in an editable widget
- Navigate back by pressing the back button

I am going to provide a template for your output to reason about your next task step by step. Fill out the <...> parts in the template with your own words. Do not include anything else in your answer except the text to fill out the template. Preserve the formatting and overall template.

=== GOOD EXAMPLE (for reference) ===
Strategic reasoning for next task direction: Previous tasks (tasks 1-5) focused heavily on watchlist management, revealing good basic functionality but also repetitive errors with group selection checkboxes. To avoid repeating the same failed approach, I should now test TECHNICAL ANALYSIS features which are critical for expert traders but remain completely untested. The natural next step is to analyze stocks already in the watchlist using charts and indicators, which builds on previous work while exploring new functionality.

{agent_config.persona_name}'s next task: Analyze 台積電 (stock code 2330) using a candlestick chart with MACD and KD technical indicators on a 1-day timeframe, then identify at least one potential buy or sell signal based on indicator crossovers.

End condition of {agent_config.persona_name}'s next task: The task is known to be completed when the chart for 台積電 is displayed with both MACD and KD indicators visible, and {agent_config.persona_name} has examined the indicators for trading signals.

Reasoning of the first action of the {agent_config.persona_name}'s next task: As an expert trader, {agent_config.persona_name} would directly search for the stock code "2330" or stock name "台積電" using the search function, as this is the fastest way to access specific stock information without browsing through lists.

Rough plan for the task in {agent_config.persona_name}'s perspective: I plan to quickly search for 台積電, navigate to its detailed chart view, add MACD and KD indicators with minimal clicks, and analyze the patterns to identify immediate trading opportunities based on my 20 years of technical analysis experience.

=== Below is the template for your answer ===
Strategic reasoning for next task direction: <REQUIRED: Based on previously attempted tasks, what direction should {agent_config.persona_name} explore next? You MUST explicitly address ALL THREE dimensions: (1) What tasks have been tried and should NOT be repeated? Be specific about which task numbers or types. (2) What is the natural next step to build on previous explorations? How does it connect to what was already tested? (3) What untested features/workflows would be valuable for {agent_config.persona_name}? Why are they important for this persona? Write 3-4 sentences covering all three points.>
{agent_config.persona_name}'s next task: <A COMPLETE workflow with CONCRETE SPECIFIC details. MUST include specific values: For stock apps, use actual stock names (台積電, 鴻海) or codes (2330, 2317), specific indicator names (MACD, KD, RSI), specific timeframes (1-min, 5-min, daily), or specific price values (NT$500). For expense apps, use specific amounts (NT$250), categories (午餐), dates (2025-11-08). BAD examples: "Add a stock to watchlist", "Set a price alert", "Record an expense". GOOD examples: "Add 台積電 (2330) to watchlist group 1", "Set price alert for 鴻海 when it drops below NT$100", "Record NT$250 lunch expense on 2025-11-08 with receipt photo". The task must describe the COMPLETE workflow including final submission/saving.>
End condition of {agent_config.persona_name}'s next task: <1 sentence starting with "The task is known to be completed when". Must describe the FINAL state that proves task completion. Include specific observable evidence: For stock apps: "when台積電 appears in watchlist with stock code 2330 visible", "when chart shows MACD and KD lines", "when alert confirmation shows target price NT$100". For expense apps: "when expense list shows NT$250 lunch entry for today", "when form clears after submission". NOT vague descriptions like "when task is done" or "when action succeeds".>
Reasoning of the first action of the {agent_config.persona_name}'s next task: <What is the first step to begin this workflow? MUST consider how {agent_config.persona_name}'s experience level affects their approach. Experts may: use search/shortcuts, navigate decisively, skip tutorials. Beginners may: look for clear labels, read descriptions carefully, proceed cautiously. Explain why this first action makes sense for THIS persona's skill level and personality.>
Rough plan for the task in {agent_config.persona_name}'s perspective: <1 sentence starting with "I plan to". Pretend you ARE {agent_config.persona_name}. Include concrete details matching the task description above. Reflect {agent_config.persona_name}'s personality traits: confident vs cautious, fast vs slow, analytical vs intuitive, patient vs impatient. Use first-person language that sounds authentic to this persona.>
'''.strip()]

    # 讓planner選擇第一個動作
    possible_action_functions, function_map = initialize_possible_actions()

    assistant_messages.append(get_next_assistant_message(system_message, user_messages, assistant_messages, model=agent_config.planner_model, functions=list(possible_action_functions.values()), function_call_option="none"))

    def parse_answer(answer):
        task = None
        task_end_condition = None
        plan = []
        strategic_reasoning = None
        for l in answer.split('\n'):
            l = l.strip()
            if l.startswith('Strategic reasoning for next task direction:'):
                strategic_reasoning = l.removeprefix('Strategic reasoning for next task direction:').strip()
            elif l.startswith(f'{agent_config.persona_name}\'s next task:'):
                task = l.removeprefix(f'{agent_config.persona_name}\'s next task:').strip()
            elif l.startswith(f'End condition of {agent_config.persona_name}\'s next task:'):
                task_end_condition = l.removeprefix(f'End condition of {agent_config.persona_name}\'s next task:').strip()
            elif l.startswith(f'Rough plan for the task in {agent_config.persona_name}\'s perspective:'):
                plan = l.removeprefix(f'Rough plan for the task in {agent_config.persona_name}\'s perspective:').strip()

        # 驗證strategic_reasoning是否提供且內容充足
        if strategic_reasoning and len(strategic_reasoning) > 30:
            # 記錄strategic reasoning以便除錯
            if prompt_recorder is not None:
                print(f"Strategic reasoning: {strategic_reasoning[:150]}...")

        return task, task_end_condition, plan, strategic_reasoning

    task, end_condition, plan, strategic_reasoning = parse_answer(assistant_messages[-1])

    valid_task = False
    for i in range(QUERY_COUNT):
        if task is not None and end_condition is not None and len(task) > 0 and len(end_condition) > 0:
            # 同時檢查是否提供了strategic_reasoning
            if strategic_reasoning is None or len(strategic_reasoning) < 30:
                print(f"警告：戰略性推理缺失或太短。Agent可能沒有考慮任務多樣性。")
            valid_task = True
            break
        retry_message = f'''You did not give a correct answer following the given template after the line "=== Below is the template for your answer ===".'''
        user_messages.append(retry_message)

        assistant_messages.append(get_next_assistant_message(system_message, user_messages, assistant_messages, model=agent_config.planner_model))
        task, end_condition, plan, strategic_reasoning = parse_answer(assistant_messages[-1])

    if not valid_task:
        if prompt_recorder is not None:
            prompt_recorder.record(zip_messages(system_message, user_messages, assistant_messages), 'plan')
        return None, None, None, None

    task = task[0].upper() + task[1:]

    first_action = prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, prompt_recorder=prompt_recorder)

    if first_action is None:
        # 也許這個計劃不可行，讓我們重新規劃
        return None, None, None, None

    return task, end_condition, plan, first_action


def prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, error_message=None, prompt_recorder=None, query_count=QUERY_COUNT):
    if query_count == 0:
        if prompt_recorder is not None:
            prompt_recorder.record(zip_messages(system_message, user_messages, assistant_messages), 'plan')
        return None

    if error_message is None:
        action_function_query = f'''
Good. Now, based on your previous answer, execute the first action (by calling a function) to start the task. Pay attention to the possible action types specified in the target widget.'''.strip()

        user_messages.append(action_function_query)

    else:
        user_messages.append(error_message)

    assistant_messages.append(get_next_assistant_message(system_message, user_messages, assistant_messages, model=agent_config.actor_model, functions=list(possible_action_functions.values())))
    response = assistant_messages[-1]

    if isinstance(response, str): # 如果模型沒有進行函數調用，則重試
        error_message = f'Call one of the given function instead of text answers.'
        return prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, error_message=error_message, prompt_recorder=prompt_recorder, query_count=query_count-1)

    if response['function']['name'] not in possible_action_functions: # 如果模型沒有調用正確的函數，則重試
        error_message = {
            'tool_call_id': response['id'],
            'name': response['function']['name'],
            'return_value': json.dumps({
                'error_message': f'You need to call a function among the given functions to select the next action or end the task for {agent_config.persona_name}. {response["function"]["name"]} is not a valid function name.'
            })
        }
        return prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, error_message=error_message, prompt_recorder=prompt_recorder, query_count=query_count-1)

    function_name = response['function']['name']
    function_to_call = function_map[function_name]
    function_params = []
    for param_name in possible_action_functions[function_name]['function']['parameters']['properties']:
        function_params.append(param_name)

    try:
        function_args = json.loads(response['function']['arguments'])
    except json.decoder.JSONDecodeError:
        error_message = {
            'tool_call_id': response['id'],
            'name': response['function']['name'],
            'return_value': json.dumps({
                'error_message': f'You did not provide the suitable parameters for the function call. Please provide the following parameters: {function_params}'
            })
        }
        return prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, error_message=error_message, prompt_recorder=prompt_recorder, query_count=query_count-1)

    processed_function_args = {}
    error_message = None
    for param_name in function_params:
        arg_value = function_args.get(param_name)
        if arg_value is None:
            error_message = {
                'tool_call_id': response['id'],
                'name': response['function']['name'],
                'return_value': json.dumps({
                    'error_message': f'You did not provide the required parameter "{param_name}".'
                })
            }
            break
        if param_name == 'target_widget_ID':
            try:
                arg_value = int(arg_value)
            except ValueError:
                error_message = {
                    'tool_call_id': response['id'],
                    'name': response['function']['name'],
                    'return_value': json.dumps({
                        'error_message': f'The value of the parameter "{param_name}" should be an integer.'
                    })
                }
                break
        processed_function_args[param_name] = arg_value

    if error_message is not None: # 如果模型沒有提供正確的參數，則重試
        return prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, error_message=error_message, prompt_recorder=prompt_recorder, query_count=query_count-1)

    action, error_message = function_to_call(**processed_function_args)

    if error_message is not None: # 如果目標widget ID無效，則重試
        error_message = {
            'tool_call_id': response['id'],
            'name': response['function']['name'],
            'return_value': json.dumps({
                'error_message': error_message
            })
        }
        return prompt_action_function(memory, system_message, user_messages, assistant_messages, possible_action_functions, function_map, error_message=error_message, prompt_recorder=prompt_recorder, query_count=query_count-1)
    
    if action is not None and action.event_type == 'set_text':
        text_input = prompt_text_input(memory, system_message, user_messages, assistant_messages, action.target_widget, prompt_recorder=prompt_recorder, caller='planner')
        action.update_input_text(text_input)
        return action

    if prompt_recorder is not None:
        prompt_recorder.record(zip_messages(system_message, user_messages, assistant_messages), 'plan')

    return action