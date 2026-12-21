# Mini Challenge Walkthrough

1. [Catch up: answers to the practice steps](#1-catch-up-answers-to-the-practice-steps)
2. [The challenge](#2-the-challenge)
3. [Build a tool, step by step](#3-build-a-tool-step-by-step)
4. [More example solutions](#4-more-example-solutions)
5. [Help for your own tool](#5-help-for-your-own-tool)
6. [Something went wrong?](#6-something-went-wrong)

Run the commands in the project folder. In Git Bash, use the macOS and Linux version with `.venv/Scripts/python.exe` instead of `.venv/bin/python`.

## 1. Catch up: answers to the practice steps

This project already has both steps finished, so you can start the challenge from here. Fill in `agent/.env` first, or copy it from your beginner project.

**Step 1.** In `agent/agent.py`, `list_food,` has no `#` in front of it.

**Step 2.** `tools/search_menu.py` has `@tool` and a real description:

```python
@tool
def search_menu(query: str) -> dict:
    """Find dishes that match a craving, such as "something spicy".

    Call it when the user describes what they feel like eating.
    """
```

Your own wording is fine too. A good description says **what** the tool does and **when** to use it.

**Why two menu tools?** `list_food` shows the whole menu. `search_menu` finds the best matches, and it can read the dish descriptions.

## 2. The challenge

**The task.** Warung Nirmala has a membership program called Nirmala Member. In a team of 2 or 3, build **one new tool** that uses the member data to solve a real problem for a member or the owner.

**The data.** `data/members.json` holds 15 members and every purchase they made in November 2026, with their points and the coupons they can swap points for. Open `data/members.xlsx` to look at the same data as a spreadsheet.

**The rules**

- Your tool must use the member data. You can use the menu too.
- No extra packages and no other APIs.
- AI help is allowed, but every member must be able to explain your code.

**Scoring**

| What the judges look at | Points |
|---|---|
| It works live: the output shows your tool and a correct answer | 30 |
| The agent uses your tool for the right questions, and only those | 25 |
| Your team can explain how it works | 25 |
| The idea is useful or fun | 20 |

## 3. Build a tool, step by step

We will build `check_points`, which tells a member how many points they have and which coupons they can use. **It is only an example, so your competition tool must be a different one.** New to coding? Follow along anyway, and you will finish with a working tool.

### Step 1. Pick one question

Start from a question a member or the owner would ask. Ours is:

> "I'm member NRM-001. How many points do I have?"

### Step 2. Write the function

Open `tools/my_tool.py` and replace the `my_tool` function, from `@tool` to the end of the file, with this:

```python
@tool
def check_points(member_id: str) -> dict:
    """Show a member's points and the coupons they can swap them for.

    Call it when a member asks about their points or coupons. `member_id`
    looks like NRM-001. If the user gives no member ID, ask for it.
    """
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    for member in data["members"]:
        if member["member_id"] == member_id.upper().strip():
            points = member["points_balance"]
            coupons = [c["code"] for c in data["program"]["coupons"] if c["points"] <= points]
            return {"name": member["name"], "points": points, "coupons_you_can_use": coupons}
    return {"message": f"No member with ID {member_id}"}
```

| Part | What it does |
|---|---|
| `@tool` | Turns the function into a tool |
| `check_points` | The name the model sees |
| `member_id: str` | A value the model fills in from the question |
| The text in `"""` | Tells the model when to use the tool |
| The code below it | Reads the member data and finds the member |
| `return` | Gives the result back to the model |

### Step 3. Test it without the agent

This does not use your API limit:

**Windows**

```bat
.venv\Scripts\python.exe -c "from tools.my_tool import check_points; print(check_points('NRM-001'))"
```

**macOS and Linux**

```bash
.venv/bin/python -c "from tools.my_tool import check_points; print(check_points('NRM-001'))"
```

You should see:

```text
{'name': 'Budi Santoso', 'points': 466, 'coupons_you_can_use': ['POTONG5K', 'POTONG10K', 'POTONG20K']}
```

### Step 4. Switch it on

In `agent/agent.py`, remove the `#` in front of `my_tool,`. Keep the name `my_tool` there: it means the file, and Strands finds your function inside it.

### Step 5. Ask the agent

**Windows**

```bat
.venv\Scripts\python.exe run.py "I'm member NRM-001. How many points do I have?"
```

**macOS and Linux**

```bash
.venv/bin/python run.py "I'm member NRM-001. How many points do I have?"
```

Look for this line, followed by an answer that says 466 points:

```text
Tool call: check_points({"member_id": "NRM-001"})
```

### Step 6. Try to fool it

Ask something that should **not** use your tool, such as `"what day is it?"`. Then ask `"how many points do I have?"` without an ID: the agent should ask for your member ID. If it picks the wrong tool, make your description clearer.

## 4. More example solutions

`tools/examples.py` has five more finished tools on the member data. Show one or two if a team is stuck, or to show what a good idea looks like.

| Tool | For | Try asking | What it shows |
|---|---|---|---|
| `member_summary` | a member | "I'm NRM-001. What do I usually order?" | Counting through a member's purchases |
| `best_coupon` | a member | "I'm NRM-015 and my order is 45000. Which coupon should I use?" | Two values, and applying the coupon rules |
| `best_sellers` | the owner | "Which dishes sold best in November?" | Adding up every purchase of every member |
| `top_members` | the owner | "Who are my best customers?" | Ranking members |
| `members_to_win_back` | the owner | "Which members haven't come back for two weeks?" | Working with dates |

To try them, remove the `#` in front of `examples,` in `agent/agent.py`. Switch `my_tool,` off first if it still has `check_points`, or the agent gets two tools called the same.

To test one without the agent, as in step 3:

**Windows**

```bat
.venv\Scripts\python.exe -c "from tools.examples import best_coupon; print(best_coupon('NRM-015', 45000))"
```

**macOS and Linux**

```bash
.venv/bin/python -c "from tools.examples import best_coupon; print(best_coupon('NRM-015', 45000))"
```

## 5. Help for your own tool

**Let the user give a value.** Put it between the brackets with its type. The model fills it in from the question:

```python
def my_tool(member_id: str, order_total: int) -> dict:
```

Use `int` for numbers and `str` for words. Mention the value in your description too.

**Read the member data.** `MEMBERS_FILE` in `my_tool.py` already points to `data/members.json`:

```python
data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
```

`data["program"]` has the points rule and the coupons, and `data["members"]` has the members. Open `data/members.xlsx` to see every field. Prices in the member data are numbers.

**Use the menu too.** `rag.list_items(rag.ensure_index())` gives every dish. Menu prices are text, such as `"Rp 22.000"`. This turns one into the number `22000`:

```python
int(dish["price"].replace("Rp", "").replace(".", ""))
```

**Return only what the question needs.** Returning the whole file makes the agent slow and uses more of your limit. A member should also never see another member's purchases.

**Handle "nothing found".** Return something clear, such as `{"message": "No member with ID NRM-099"}`, so the agent does not have to guess.

**Before you present**, check that everyone in your team can answer:

- How does the model know when to use your tool?
- What does your tool return?
- What happens if you remove `@tool`?

## 6. Something went wrong?

| What you see | What to do |
|---|---|
| `error: typing mistake in ...` | Open that file at that line. Look for a missing `:`, `"` or bracket |
| `unrecognized tool specification`, or a long error with `must contain @tool` | `@tool` is missing above your function |
| `Tool call: (none)` | Check the `#` is gone in `agent/agent.py` and the file is saved. Then make your description clearer |
| `cannot import name 'search_menu'` | The function was renamed. Change it back to `search_menu`; only your own tool in `my_tool.py` may have a new name |
| The wrong tool is called | Say in your description when to use it, and when not to |
| The tool is called but the answer is wrong, or the agent mentions an error | Test the function without the agent, as in section 3, step 3 |
| `RateLimitError` or `429` | Wait a minute and try again. If it stays, the daily limit may be used up: a free OpenRouter key allows 50 requests a day, about 25 questions. Use a teammate's key |
| `LLM_API_KEY is not set` | Fill in `agent/.env` |
