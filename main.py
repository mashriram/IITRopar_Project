import os
import json
import whisper
import textwrap
from gtts import gTTS
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

# --- CONFIGURATION ---
# REPLACE WITH YOUR GROQ API KEY
load_dotenv()
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

OUTPUT_DIR = "studio_output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

llm = ChatGroq(model_name="openai/gpt-oss-120b", temperature=0.1)

# --- 1. STATE DEFINITIONS ---


class VisualEvent(TypedDict):
    start: float
    end: float
    text_content: str
    visual_style: str
    keywords: List[str]
    color_theme: str


class StudioState(TypedDict):
    topic: str
    script_text: str
    audio_path: str
    segments: List[Dict]
    visual_plan: List[VisualEvent]
    manim_code: str


# --- 2. AGENTS ---


def script_agent(state: StudioState):
    print("--- [1] SCRIPT AGENT: Writing Script ---")
    prompt = f"""
    Write a 3-sentence educational script about: {state["topic"]}.
    Ensure the sentences are concise and rhythmic.
    Return ONLY the raw text.
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"script_text": response.content}


def audio_agent(state: StudioState):
    print("--- [2] AUDIO AGENT: Synthesizing & Syncing ---")
    mp3_path = os.path.join(OUTPUT_DIR, "voiceover.mp3")

    # 1. Generate Audio
    tts = gTTS(text=state["script_text"], lang="en", slow=False)
    tts.save(mp3_path)

    # 2. Force Alignment (Local Whisper)
    print("   [Tool] Whisper aligning timestamps...")
    model = whisper.load_model("base")
    result = model.transcribe(mp3_path)

    clean_segments = []
    for s in result["segments"]:
        clean_segments.append(
            {"text": s["text"].strip(), "start": s["start"], "end": s["end"]}
        )

    return {"audio_path": mp3_path, "segments": clean_segments}


def layout_director_agent(state: StudioState):
    print("--- [3] LAYOUT AGENT: Designing Visuals ---")

    prompt = f"""
    You are a Creative Director.
    Audio Segments: {json.dumps(state["segments"])}
    
    For EACH segment, choose a 'visual_style' and 'keywords'.
    
    Styles:
    1. 'Headline': Big centered text.
    2. 'Network': Nodes connected by lines.
    3. 'Grid': 2x2 grid of squares.
    4. 'List': Bullet points of keywords.
    5. 'Process': Arrow pointing Right.
    
    Return JSON:
    {{
      "plan": [
        {{
          "segment_index": 0,
          "visual_style": "Headline", 
          "keywords": ["Title"],
          "color_theme": "BLUE"
        }}
      ]
    }}
    """

    response = llm.invoke(
        [SystemMessage(content="Output only valid JSON."), HumanMessage(content=prompt)]
    )

    try:
        content = response.content
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        data = json.loads(content)

        final_plan = []
        for item in data["plan"]:
            idx = item["segment_index"]
            if idx < len(state["segments"]):
                seg = state["segments"][idx]
                final_plan.append(
                    {
                        "start": seg["start"],
                        "end": seg["end"],
                        "text_content": seg["text"],
                        "visual_style": item["visual_style"],
                        "keywords": item["keywords"],
                        "color_theme": item["color_theme"],
                    }
                )
        return {"visual_plan": final_plan}
    except Exception as e:
        print(f"JSON Error: {e}")
        return {"visual_plan": []}


def code_generator_agent(state: StudioState):
    print("--- [4] CODE AGENT: Writing Robust Manim Code ---")

    plan_str = json.dumps(state["visual_plan"], indent=2)
    audio_path = os.path.abspath(state["audio_path"]).replace("\\", "/")

    # We explicitly instruct the LLM to use textwrap and try-except blocks
    prompt = f"""
    Write a ROBUST `scene.py` using Manim.
    
    CONTEXT:
    Audio: "{audio_path}"
    Plan: {plan_str}
    
    CRITICAL REQUIREMENTS:
    1. Import `textwrap`.
    2. Define `class AI_Scene(Scene)`.
    3. In `construct(self)`, add sound first.
    4. Loop through the plan. Inside the loop:
       - WRAP the logic in a `try: ... except:` block.
       - If visual generation fails, print error and just `self.wait(duration)`.
    
    SUBTITLE LOGIC:
    - Use `wrapped_text = textwrap.fill(item['text_content'], width=40)`
    - Create `Text(wrapped_text, font_size=24).to_edge(DOWN)`
    
    SYNC LOGIC:
    - Calculate `duration = item['end'] - item['start']`.
    - Set animation `run_time = min(1.5, duration)`.
    - `wait_time = duration - run_time`.
    - If `wait_time < 0`, set it to 0.
    
    VISUALS (Inside Try Block):
    - 'Network': Create VGroup of 3 Dots and Lines.
    - 'Grid': Create VGroup of 4 Squares (2x2).
    - 'List': Create VGroup of Text objects for keywords.
    - 'Headline': Text(keywords[0], font_size=60).
    
    CLEANUP:
    - `self.play(FadeOut(all_objects))` at end of loop.
    
    Return ONLY Python code.
    """

    response = llm.invoke([HumanMessage(content=prompt)])
    code = response.content.replace("```python", "").replace("```", "")

    code_path = os.path.join(OUTPUT_DIR, "scene.py")
    with open(code_path, "w") as f:
        f.write(code)

    return {"manim_code": code_path}


def render_node(state: StudioState):
    print("--- [5] RENDER AGENT: Compiling ---")
    # -ql for 480p (Fast testing), change to -qh for 1080p
    cmd = f"manim -ql --media_dir {OUTPUT_DIR} {state['manim_code']} AI_Scene"
    os.system(cmd)
    return {}


# --- 3. WORKFLOW ---

workflow = StateGraph(StudioState)
workflow.add_node("script", script_agent)
workflow.add_node("audio", audio_agent)
workflow.add_node("layout", layout_director_agent)
workflow.add_node("coder", code_generator_agent)
workflow.add_node("render", render_node)

workflow.set_entry_point("script")
workflow.add_edge("script", "audio")
workflow.add_edge("audio", "layout")
workflow.add_edge("layout", "coder")
workflow.add_edge("coder", "render")
workflow.add_edge("render", END)

app = workflow.compile()

if __name__ == "__main__":
    topic = input("Enter Topic (e.g., 'Quantum Computing'): ")
    app.invoke({"topic": topic})
