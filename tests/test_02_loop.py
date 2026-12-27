from offgrid import config, loop

from .conftest import ScriptedModel, call, says


class FakeTools:
    """Tools that finish when asked to, and remember what they were asked."""

    def __init__(self):
        self.case = type("Case", (), {"done": False})()
        self.used = []

    def use(self, one):
        name = one["function"]["name"]
        self.used.append(name)
        self.case.done = name == "finish"
        return {"role": "tool", "tool_name": name, "content": f"{name} ok"}

    def next_step(self):
        return "Next: finish."


def start():
    return [{"role": "system", "content": "rules"}, {"role": "user", "content": "bill"}]


def test_runs_tools_until_done():
    tools, messages = FakeTools(), start()
    loop.work(tools, messages, ScriptedModel(says(call("look")), says(call("finish"))))
    assert tools.used == ["look", "finish"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "tool", "assistant", "tool"]


def test_the_model_sees_what_its_tool_said():
    model = ScriptedModel(says(call("look")), says(call("finish")))
    loop.work(FakeTools(), start(), model)
    assert model.asked[1][-1]["content"] == "look ok"


def test_several_calls_in_one_reply_all_run():
    tools = FakeTools()
    loop.work(tools, start(), ScriptedModel(says(call("a"), call("b"), call("finish"))))
    assert tools.used == ["a", "b", "finish"]


def test_talking_instead_of_working_gets_a_nudge():
    model = ScriptedModel(says(content="The bill looks fine."), says(call("finish")))
    loop.work(FakeTools(), start(), model)
    assert "Next: finish." in model.asked[1][-1]["content"]


def test_stops_when_out_of_steps(monkeypatch):
    monkeypatch.setattr(config, "MAX_STEPS", 3)
    tools, model = FakeTools(), ScriptedModel(*[says(call("look"))] * 10)
    loop.work(tools, start(), model)
    assert len(model.asked) == 3
    assert not tools.case.done


def test_earlier_messages_never_change():
    """Ollama can reuse its work only if the start of the conversation stays identical."""
    model = ScriptedModel(says(call("a")), says(call("b")), says(call("finish")))
    loop.work(FakeTools(), start(), model)
    for before, after in zip(model.asked, model.asked[1:], strict=False):
        assert after[: len(before)] == before


def test_every_step_is_offered_for_saving():
    saved = []
    loop.work(
        FakeTools(), start(), ScriptedModel(says(call("finish"))), lambda new, **info: saved.append((new, info["kind"]))
    )
    assert [kind for _, kind in saved] == ["model", "tools"]


def test_carries_on_when_the_last_reply_was_never_acted_on():
    tools, model = FakeTools(), ScriptedModel()
    loop.work(tools, [*start(), says(call("finish"))], model)
    assert tools.used == ["finish"]
    assert model.asked == []
