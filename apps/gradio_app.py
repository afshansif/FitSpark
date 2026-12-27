# PART CODE: <write the code your instructor gave you for Part 4>
"""Step 4.8: one Gradio app for each classification model.

    python apps/gradio_app.py logistic    http://127.0.0.1:7860
    python apps/gradio_app.py forest      http://127.0.0.1:7861
"""
import logging
import sys
import traceback

import gradio as gr

from fitspark.features import CLS_CATEGORICAL, CLS_NUMERIC
from fitspark.predict import CHOICES, FIELDS, Predictor, validate
from fitspark.session import get_spark

PORTS = {"logistic": 7860, "forest": 7861}
TITLES = {"logistic": "Logistic regression", "forest": "Random forest"}
NAMES = CLS_NUMERIC + CLS_CATEGORICAL
log = logging.getLogger("fitspark.gradio")


def make_predict(predictor, model):
    def predict(*args):
        values = dict(zip(NAMES, args))
        log.info("input %s", values)
        try:
            probs = predictor.workout(validate(values, NAMES), model)
            log.info("output %s", probs)
            best = max(probs, key=probs.get)
            return f"{best}\n\n" + "\n".join(f"{k}: {v:.1%}" for k, v in sorted(probs.items(), key=lambda x: -x[1]))
        except ValueError as e:
            log.warning("refused: %s", e)
            return f"Please correct the input: {e}"
        except Exception:
            log.error(traceback.format_exc())
            return "Error:\n" + traceback.format_exc()
    return predict


def build(predictor, model):
    # Plain number boxes, not sliders, so that an invalid value can be typed and tested.
    inputs = [gr.Number(label=FIELDS[n][0], value=FIELDS[n][3]) for n in CLS_NUMERIC]
    inputs += [gr.Dropdown(CHOICES[n], label=n.replace("_", " ").capitalize(), value=CHOICES[n][0]) for n in CLS_CATEGORICAL]
    return gr.Interface(make_predict(predictor, model), inputs, gr.Textbox(label="Workout type", lines=7),
                        title=f"FitSpark: {TITLES[model]}", flagging_mode="never", analytics_enabled=False,
                        description="Predicts the workout type from one session. Not medical advice.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler("gradio_app.log")])
    model = sys.argv[1] if len(sys.argv) > 1 else "forest"
    if model not in PORTS:
        sys.exit(__doc__)
    build(Predictor(get_spark(f"fitspark-gradio-{model}"), names=(model,)), model).launch(
        server_name="127.0.0.1", server_port=PORTS[model])
