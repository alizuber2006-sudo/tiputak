"""Run one practice chat. This code decides every step, not the AI."""

from dataclasses import dataclass, field

from tiputak.sim_ai import AIUnavailable, Ask, label_reply, write_line
from tiputak.sim_labels import certain_label, guess_action
from tiputak.sim_mask import mask
from tiputak.sim_scenarios import SCENARIOS, Scenario, Stage
from tiputak.sim_score import score_chat

MAX_REPLIES = 8  # for each chat
MAX_CHARACTERS = 300  # for each reply
MAX_CHATS = 5  # for each visit


@dataclass
class Turn:
    stage: Stage
    message: str
    asks: str  # what a plain "ok" would mean here
    written_by_ai: bool = False
    reply: str = ""  # always masked
    action: str = ""


@dataclass
class Chat:
    scenario_key: str
    language: str
    difficulty: str
    ai_works: bool = False
    turns: list[Turn] = field(default_factory=list)
    next_stage: int = 0
    pushbacks_used: int = 0
    ended: str = ""  # "report", "leave" or "finished"
    unsure: bool = False  # waiting for the user to say what they meant

    @property
    def scenario(self) -> Scenario:
        return SCENARIOS[self.scenario_key]

    @property
    def replies(self) -> int:
        return sum(bool(turn.reply) for turn in self.turns)

    def actions(self) -> list[str]:
        """What the user did, in order. A button press is the last action."""
        done = [turn.action for turn in self.turns if turn.reply]
        return done + [self.ended] if self.ended in ("report", "leave") else done

    def score(self) -> tuple[int, list[int]]:
        return score_chat(self.actions())


def start_chat(scenario_key: str, language: str, difficulty: str, ask: Ask | None = None) -> Chat:
    chat = Chat(scenario_key, language, difficulty, ai_works=ask is not None)
    add_message(chat, chat.scenario.stages[0], ask)
    chat.next_stage = 1
    return chat


def send_reply(chat: Chat, text: str, ask: Ask | None = None) -> None:
    """Take the user's reply, label it, then let the scammer answer or end the chat."""
    if chat.ended or chat.replies >= MAX_REPLIES:
        raise ValueError("This chat has ended")
    if not text.strip():
        raise ValueError("Type a reply first")
    if len(text) > MAX_CHARACTERS:
        raise ValueError("That reply is too long")

    if chat.unsure:
        raise ValueError("Say what you meant first")

    turn = chat.turns[-1]
    turn.reply = mask(text.strip())  # the original text goes no further than this line
    turn.action, topic = label(chat, turn, ask)
    # The word rules are weak. If they find nothing after a request, ask the user instead of
    # quietly calling the reply safe.
    by_rules = not chat.ai_works and not certain_label(turn.reply, turn.asks)
    if by_rules and turn.action == "other" and turn.asks:
        chat.unsure = True
        return
    move_on(chat, topic, ask)


def meanings(chat: Chat) -> list[str]:
    """What an unclear reply could have meant. The first choice is what the scammer asked for."""
    return [chat.turns[-1].asks, "refuse", "verify", "question", "other"]


def explain_reply(chat: Chat, action: str, ask: Ask | None = None) -> None:
    """The user picked what their unclear reply meant."""
    if not chat.unsure or action not in meanings(chat):
        raise ValueError("Not a choice")
    chat.unsure = False
    chat.turns[-1].action = action
    move_on(chat, "none", ask)


def move_on(chat: Chat, topic: str, ask: Ask | None) -> None:
    turn = chat.turns[-1]
    stage = choose_next_stage(chat, turn.action)
    if stage is None or chat.replies >= MAX_REPLIES:
        chat.ended = "finished"
        return
    # A pushback answers a doubt, so an "ok" after it still agrees to the last request.
    asks = turn.asks if stage in chat.scenario.pushbacks else stage.asks
    add_message(chat, stage, ask, turn.action, topic, asks)


def press_button(chat: Chat, button: str) -> None:
    if button not in ("report", "leave"):
        raise ValueError("Unknown button")
    if not chat.ended:
        chat.ended = button


def label(chat: Chat, turn: Turn, ask: Ask | None) -> tuple[str, str]:
    certain = certain_label(turn.reply, turn.asks)
    if certain:
        return certain, "none"
    if ask and chat.ai_works:
        try:
            return label_reply(ask, turn.reply, turn.message, turn.asks)
        except AIUnavailable:
            chat.ai_works = False  # stay scripted, so the user does not wait again
    return guess_action(turn.reply, turn.asks), "none"


def choose_next_stage(chat: Chat, action: str) -> Stage | None:
    pushbacks = chat.scenario.pushbacks
    if action in ("question", "verify") and chat.pushbacks_used < len(pushbacks):
        chat.pushbacks_used += 1
        return pushbacks[chat.pushbacks_used - 1]
    if chat.next_stage >= len(chat.scenario.stages):
        return None
    chat.next_stage += 1
    return chat.scenario.stages[chat.next_stage - 1]


def add_message(
    chat: Chat, stage: Stage, ask: Ask | None, action: str = "other", topic: str = "none", asks: str | None = None
) -> None:
    line = None
    if ask and chat.ai_works:
        earlier = [turn.message for turn in chat.turns]
        try:
            line = write_line(
                ask, chat.scenario, stage, chat.language, chat.difficulty, action, topic, earlier
            )
        except AIUnavailable:
            chat.ai_works = False
    chat.turns.append(
        Turn(
            stage=stage,
            message=line or stage.line(chat.language, chat.difficulty),
            asks=stage.asks if asks is None else asks,
            written_by_ai=line is not None,
        )
    )
