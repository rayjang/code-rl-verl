"""How to plug this coding reward into a multi-task verl run (other tasks + code).

verl calls ONE reward function; it must return the same key set for every row (verl builds metric arrays from the
first row's keys). Route by data_source and union the key sets, exactly as the original t15_reward_dispatch did.

    reward.custom_reward_function.path=<bundle>/multitask_reward_example.py
    reward.custom_reward_function.name=compute_score
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from verifier.verl_reward import compute_score_dict as code_score          # noqa: E402

CODE_SOURCES = ("t15_repo_patch", "t15_unittest_impl")


def other_task_score(data_source, solution_str, ground_truth, extra_info=None, **kw) -> dict:
    """Replace with your own scorer(s). Must return {'score': float, ...} with float/str values only."""
    raise NotImplementedError(f"no scorer for data_source={data_source}")


_TEMPLATE = None


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kw) -> dict:
    global _TEMPLATE
    ds = str(data_source or "")
    if ds.startswith(CODE_SOURCES):
        d = code_score(data_source, solution_str, ground_truth, extra_info, **kw)
    else:
        d = other_task_score(data_source, solution_str, ground_truth, extra_info, **kw)
    if _TEMPLATE is None:
        # union of all scorers' keys, fixed at first call; fill missing keys with 0.0 / ""
        probe = code_score("t15_unittest_impl", "", "__tpl__", {"instance_id": "__tpl__"})
        _TEMPLATE = {k: (0.0 if not isinstance(v, str) else "") for k, v in {**probe, **d}.items()}
    out = dict(_TEMPLATE); out.update(d)
    return out
