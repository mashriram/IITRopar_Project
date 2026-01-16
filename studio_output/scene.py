
# scene.py
import textwrap
from manim import *

# ----------------------------------------------------------------------
# Plan data – normally this would be loaded from a JSON file or passed in,
# but we embed it here for a self‑contained example.
# ----------------------------------------------------------------------
PLAN = [
    {
        "start": 0.0,
        "end": 8.88,
        "text_content": "AI learns patterns. Turning data into insight. A digital mind that never sleeps. It powers predictions.",
        "visual_style": "Headline",
        "keywords": ["AI", "Patterns", "Insight", "Prediction"],
        "color_theme": "BLUE",
    },
    {
        "start": 8.88,
        "end": 15.84,
        "text_content": "From weather forecasts to personalized playlists. Shaping our daily flow. Guided by ethics and",
        "visual_style": "Grid",
        "keywords": ["Weather Forecasts", "Personalized Playlists", "Daily Flow", "Ethics"],
        "color_theme": "GREEN",
    },
    {
        "start": 15.84,
        "end": 20.32,
        "text_content": "transparency. We steer its growth toward a future we all share.",
        "visual_style": "Process",
        "keywords": ["Transparency", "Growth", "Future", "Shared"],
        "color_theme": "ORANGE",
    },
]

# ----------------------------------------------------------------------
class AI_Scene(Scene):
    def construct(self):
        # ------------------------------------------------------------------
        # 1️⃣  Add the voice‑over sound track (must be the first visual element)
        # ------------------------------------------------------------------
        audio_path = "/home/mukundan/software/IITRPR-Proj/studio_output/voiceover.mp3"
        self.add_sound(audio_path)

        # ------------------------------------------------------------------
        # 2️⃣  Iterate over the plan, creating visuals and subtitles.
        # ------------------------------------------------------------------
        for item in PLAN:
            # --------------------------------------------------------------
            #   a)  Compute timing information
            # --------------------------------------------------------------
            duration = max(item.get("end", 0) - item.get("start", 0), 0)
            run_time = min(1.5, duration)
            wait_time = max(duration - run_time, 0)

            # --------------------------------------------------------------
            #   b)  Prepare subtitle (common to every block)
            # --------------------------------------------------------------
            raw_text = item.get("text_content", "")
            wrapped_text = textwrap.fill(raw_text, width=40)
            subtitle = (
                Text(wrapped_text, font_size=24, color=WHITE)
                .to_edge(DOWN)
                .add_background_rectangle(opacity=0.6)
            )

            # --------------------------------------------------------------
            #   c)  Visual generation – wrapped in a robust try/except block
            # --------------------------------------------------------------
            all_objects = VGroup()  # will hold everything we need to clean up
            try:
                style = item.get("visual_style", "").lower()
                keywords = item.get("keywords", [])
                color_name = item.get("color_theme", "WHITE").upper()
                theme_color = getattr(constants, color_name, WHITE)

                # ---------- Network ----------
                if style == "network":
                    # three dots
                    dots = VGroup(*[Dot(radius=0.12, color=theme_color) for _ in range(3)])
                    dots.arrange_in_grid(cols=3, buff=1.0)
                    # lines connecting them
                    lines = VGroup(
                        Line(dots[0].get_center(), dots[1].get_center(), color=theme_color),
                        Line(dots[1].get_center(), dots[2].get_center(), color=theme_color),
                        Line(dots[2].get_center(), dots[0].get_center(), color=theme_color),
                    )
                    visual = VGroup(dots, lines).shift(UP * 1.5)

                # ---------- Grid ----------
                elif style == "grid":
                    squares = VGroup()
                    for i in range(4):
                        sq = Square(side_length=1.2, color=theme_color, fill_opacity=0.2)
                        squares.add(sq)
                    squares.arrange_in_grid(cols=2, rows=2, buff=0.3).shift(UP * 1.5)
                    visual = squares

                # ---------- List ----------
                elif style in {"list", "process"}:
                    txts = VGroup()
                    for kw in keywords:
                        txt = Text(kw, font_size=28, color=theme_color)
                        txts.add(txt)
                    txts.arrange(DOWN, center=False, buff=0.4).shift(UP * 1.5)
                    visual = txts

                # ---------- Headline ----------
                elif style == "headline":
                    # Show the first keyword as a big headline
                    headline_word = keywords[0] if keywords else "AI"
                    visual = Text(headline_word, font_size=60, color=theme_color).shift(UP * 1.5)

                else:
                    # Fallback – just a simple placeholder rectangle
                    visual = Rectangle(width=4, height=2, color=theme_color, fill_opacity=0.1).shift(UP * 1.5)

                # ----------------------------------------------------------
                #   d)  Play the visual + subtitle
                # ----------------------------------------------------------
                all_objects.add(visual, subtitle)

                self.play(FadeIn(visual, run_time=run_time))
                self.play(FadeIn(subtitle, run_time=0.5))
                if wait_time > 0:
                    self.wait(wait_time)

            except Exception as e:
                # ----------------------------------------------------------
                #   e)  If anything goes wrong, log and just wait the full duration
                # ----------------------------------------------------------
                print(f"[AI_Scene] Visual generation failed for block starting at {item.get('start')}: {e}")
                self.wait(duration)

            finally:
                # ----------------------------------------------------------
                #   f)  Clean‑up: fade everything out before the next block
                # ----------------------------------------------------------
                if all_objects:
                    self.play(FadeOut(all_objects, run_time=0.8))
