"""Companion-parity surfaces: connectors, feed, people, library, spaces,
ideas, background tasks, secure-vault approvals, reactions and widgets.

Original implementation. Everything here is an offline, in-memory model of
the experience layer: connector entries are permission-state placeholders
(no real account is contacted), the vault never stores raw secrets, and
background tasks are deterministic simulations until real providers attach.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum


def _id() -> str:
    return uuid.uuid4().hex[:10]


# ---------------------------------------------------------------- connectors
class ConnectorStatus(str, Enum):
    NOT_CONNECTED = "not_connected"
    CONNECTED = "connected"
    NEEDS_REAUTH = "needs_reauth"
    PAUSED = "paused"


@dataclass
class Connector:
    id: str
    name: str
    icon: str
    category: str
    scopes: list[str]
    status: ConnectorStatus = ConnectorStatus.NOT_CONNECTED
    account_hint: str = ""          # e.g. masked email; never a credential
    last_sync: float | None = None

    def connect(self, account_hint: str = "") -> None:
        self.status = ConnectorStatus.CONNECTED
        self.account_hint = account_hint
        self.last_sync = time.time()

    def disconnect(self) -> None:
        self.status = ConnectorStatus.NOT_CONNECTED
        self.account_hint = ""
        self.last_sync = None

    def pause(self) -> None:
        if self.status is ConnectorStatus.CONNECTED:
            self.status = ConnectorStatus.PAUSED

    @property
    def can_read(self) -> bool:
        return self.status is ConnectorStatus.CONNECTED


DEFAULT_CONNECTORS: tuple[tuple[str, str, str, str, list[str]], ...] = (
    ("gmail", "Gmail", "✉️", "mail", ["read mail", "draft", "send with approval"]),
    ("calendar", "Google Calendar", "📅", "calendar", ["read events", "create with approval"]),
    ("drive", "Google Drive", "📁", "files", ["search files", "share with approval"]),
    ("instagram", "Instagram", "📸", "social", ["read profile", "post with approval"]),
    ("youtube", "YouTube", "▶️", "social", ["read channel", "upload with approval"]),
    ("spotify", "Spotify", "🎵", "music", ["read library", "control playback"]),
    ("github", "GitHub", "🐙", "dev", ["read repos", "write with approval"]),
    ("whatsapp", "WhatsApp", "💬", "messages", ["read chats", "send with approval"]),
)


class ConnectorHub:
    def __init__(self) -> None:
        self._items = {cid: Connector(cid, name, icon, cat, list(scopes))
                       for cid, name, icon, cat, scopes in DEFAULT_CONNECTORS}

    def all(self) -> list[Connector]:
        return list(self._items.values())

    def get(self, connector_id: str) -> Connector:
        return self._items[connector_id]

    def connected(self) -> list[Connector]:
        return [c for c in self._items.values() if c.can_read]


# ---------------------------------------------------------------------- feed
@dataclass
class FeedUnit:
    id: str
    kind: str            # briefing | idea | reminder | insight | checkin
    title: str
    body: str
    created_at: float = field(default_factory=time.time)
    saved: bool = False
    dismissed: bool = False


class Feed:
    """Proactive personal feed generated from goals/tasks/memory context."""

    def __init__(self, prompt: str = "Jobs, AI skills, health and one useful idea a day") -> None:
        self.prompt = prompt
        self.units: list[FeedUnit] = []

    def generate(self, *, open_tasks: int = 0, goals: list[str] | None = None,
                 memories: int = 0) -> list[FeedUnit]:
        goals = goals or []
        fresh = [FeedUnit(_id(), "briefing", "Morning briefing",
                          f"{open_tasks} open task(s), {len(goals)} goal(s) in motion, "
                          f"{memories} memories working for you. Feed focus: {self.prompt}.")]
        if goals:
            fresh.append(FeedUnit(_id(), "insight", "Goal momentum",
                                  f"“{goals[0]}” — one 25-minute block today keeps the streak alive."))
        fresh.append(FeedUnit(_id(), "idea", "Idea for today",
                              "Turn one repeated task into a template Rishu can run for you."))
        self.units = fresh + [u for u in self.units if not u.dismissed]
        return fresh

    def save(self, unit_id: str) -> None:
        for u in self.units:
            if u.id == unit_id:
                u.saved = True

    def dismiss(self, unit_id: str) -> None:
        for u in self.units:
            if u.id == unit_id:
                u.dismissed = True

    def visible(self) -> list[FeedUnit]:
        return [u for u in self.units if not u.dismissed]


# -------------------------------------------------------------------- people
@dataclass
class Person:
    id: str
    name: str
    relation: str = ""
    notes: str = ""
    last_interaction: float | None = None


class PeopleGraph:
    def __init__(self) -> None:
        self._people: dict[str, Person] = {}

    def add(self, name: str, relation: str = "", notes: str = "") -> Person:
        person = Person(_id(), name.strip(), relation, notes)
        self._people[person.id] = person
        return person

    def search(self, query: str) -> list[Person]:
        q = query.lower()
        return [p for p in self._people.values()
                if q in p.name.lower() or q in p.relation.lower() or q in p.notes.lower()]

    def all(self) -> list[Person]:
        return list(self._people.values())


# ------------------------------------------------------------------- library
@dataclass
class LibraryItem:
    id: str
    name: str
    kind: str = "file"       # file | image | audio | document | space
    size_bytes: int = 0
    created_at: float = field(default_factory=time.time)


class Library:
    def __init__(self) -> None:
        self.items: list[LibraryItem] = []

    def add(self, name: str, kind: str = "file", size_bytes: int = 0) -> LibraryItem:
        item = LibraryItem(_id(), name, kind, size_bytes)
        self.items.insert(0, item)
        return item

    def search(self, query: str) -> list[LibraryItem]:
        return [i for i in self.items if query.lower() in i.name.lower()]


# ------------------------------------------------------------- spaces/ideas
@dataclass
class Space:
    id: str
    name: str
    icon: str
    description: str
    state: dict = field(default_factory=dict)


DEFAULT_SPACES: tuple[tuple[str, str, str], ...] = (
    ("Habit Tracker", "🌱", "Daily streaks that Rishu nudges you about"),
    ("Budget Buddy", "💰", "Spending snapshot and savings goal"),
    ("Study Planner", "📚", "Sessions, revision and focus timer"),
    ("Workout Log", "🏋️", "Sets, streaks and recovery notes"),
    ("Job Hunt Board", "🎯", "Applications, interviews and follow-ups"),
    ("Content Studio", "🎬", "Ideas, scripts and posting calendar"),
)


class Spaces:
    def __init__(self) -> None:
        self._spaces = [Space(_id(), n, i, d) for n, i, d in DEFAULT_SPACES]

    def all(self) -> list[Space]:
        return list(self._spaces)

    def create(self, name: str, icon: str = "✨", description: str = "") -> Space:
        space = Space(_id(), name, icon, description)
        self._spaces.insert(0, space)
        return space


@dataclass
class Idea:
    id: str
    title: str
    detail: str = ""
    acted: bool = False


class Ideas:
    def __init__(self) -> None:
        self.items: list[Idea] = [
            Idea(_id(), "Morning voice briefing", "Rishu reads your day in 60 seconds"),
            Idea(_id(), "Interview mock with Rishu", "Voice practice with instant feedback"),
            Idea(_id(), "Auto follow-up drafts", "Approval-first drafts for pending threads"),
        ]

    def add(self, title: str, detail: str = "") -> Idea:
        idea = Idea(_id(), title, detail)
        self.items.insert(0, idea)
        return idea

    def act(self, idea_id: str) -> Idea | None:
        for idea in self.items:
            if idea.id == idea_id:
                idea.acted = True
                return idea
        return None


# --------------------------------------------------------- background tasks
class TaskPhase(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    DONE = "done"
    FAILED = "failed"


@dataclass
class BackgroundTask:
    id: str
    title: str
    steps: list[str]
    phase: TaskPhase = TaskPhase.QUEUED
    step_index: int = 0
    result: str = ""

    @property
    def progress(self) -> float:
        if self.phase is TaskPhase.DONE:
            return 1.0
        return self.step_index / max(1, len(self.steps))

    def advance(self) -> TaskPhase:
        """Deterministic simulation step (real workers attach later)."""
        if self.phase in (TaskPhase.DONE, TaskPhase.FAILED):
            return self.phase
        self.phase = TaskPhase.RUNNING
        self.step_index += 1
        if self.step_index >= len(self.steps):
            self.phase = TaskPhase.DONE
            self.result = "Completed (demo simulation — no external action taken)."
        return self.phase


class TaskBoard:
    def __init__(self) -> None:
        self.tasks: list[BackgroundTask] = []

    def delegate(self, title: str, steps: list[str] | None = None) -> BackgroundTask:
        task = BackgroundTask(_id(), title,
                              steps or ["Understand request", "Gather context",
                                        "Prepare result", "Verify before reporting"])
        self.tasks.insert(0, task)
        return task

    def active(self) -> list[BackgroundTask]:
        return [t for t in self.tasks if t.phase not in (TaskPhase.DONE, TaskPhase.FAILED)]


# ------------------------------------------------------------ secure vault
@dataclass
class VaultEntry:
    id: str
    service: str
    label: str
    # Only a masked hint is ever kept here — raw secrets belong to the
    # platform secure-storage flow, never to this model or to chat.
    masked_hint: str = "••••"


@dataclass
class ApprovalCard:
    id: str
    action: str
    detail: str
    risk: str = "medium"
    decided: bool | None = None     # None = pending

    def decide(self, approved: bool) -> bool:
        if self.decided is not None:
            return False
        self.decided = approved
        return True


class SecureVault:
    def __init__(self) -> None:
        self.entries: list[VaultEntry] = []
        self.approvals: list[ApprovalCard] = []

    def add_entry(self, service: str, label: str) -> VaultEntry:
        entry = VaultEntry(_id(), service, label)
        self.entries.append(entry)
        return entry

    def request_approval(self, action: str, detail: str, risk: str = "medium") -> ApprovalCard:
        card = ApprovalCard(_id(), action, detail, risk)
        self.approvals.insert(0, card)
        return card

    def pending(self) -> list[ApprovalCard]:
        return [a for a in self.approvals if a.decided is None]


# ------------------------------------------------- chat widgets / reactions
@dataclass
class OptionsWidget:
    """One-tap reply options shown under a message."""
    options: list[str]

    def __post_init__(self) -> None:
        self.options = [o.strip() for o in self.options if o.strip()][:4]
        if not self.options:
            raise ValueError("options widget needs at least one option")


@dataclass
class VoiceNote:
    duration_s: float
    transcript: str = ""
    waveform: list[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.duration_s <= 0:
            raise ValueError("voice note duration must be positive")
        self.waveform = [max(0.05, min(1.0, v)) for v in self.waveform] or \
            [0.3, 0.6, 0.9, 0.5, 0.8, 0.4, 0.7, 0.35]


REACTIONS = ("❤️", "🔥", "👍", "😂", "🙏")


@dataclass
class Reaction:
    message_id: str
    emoji: str

    def __post_init__(self) -> None:
        if self.emoji not in REACTIONS:
            raise ValueError(f"unsupported reaction {self.emoji!r}")


@dataclass
class Personality:
    name_style: str = "Tanglish + English"
    tone: str = "Friendly & focused"
    emoji_level: int = 2          # 0 none … 3 expressive
    proactiveness: int = 2        # 0 quiet … 3 proactive
    voice_speed: float = 1.0
    daily_checkin: bool = True

    def __post_init__(self) -> None:
        self.emoji_level = max(0, min(3, self.emoji_level))
        self.proactiveness = max(0, min(3, self.proactiveness))
        self.voice_speed = max(0.5, min(2.0, self.voice_speed))


class ParityHub:
    """One object wiring every parity surface for API/UI layers."""

    def __init__(self) -> None:
        self.connectors = ConnectorHub()
        self.feed = Feed()
        self.people = PeopleGraph()
        self.library = Library()
        self.spaces = Spaces()
        self.ideas = Ideas()
        self.tasks = TaskBoard()
        self.vault = SecureVault()
        self.personality = Personality()
        self.reactions: list[Reaction] = []

    def react(self, message_id: str, emoji: str) -> Reaction:
        reaction = Reaction(message_id, emoji)
        self.reactions.append(reaction)
        return reaction

    def summary(self) -> dict:
        return {
            "connectors_connected": len(self.connectors.connected()),
            "feed_units": len(self.feed.visible()),
            "people": len(self.people.all()),
            "library_items": len(self.library.items),
            "spaces": len(self.spaces.all()),
            "ideas": len(self.ideas.items),
            "active_tasks": len(self.tasks.active()),
            "pending_approvals": len(self.vault.pending()),
        }


# ------------------------------------------------------------ A-Z workflows
@dataclass(frozen=True)
class WorkflowSpec:
    kind: str
    name: str
    icon: str
    category: str
    steps: tuple[str, ...]
    external: bool = False       # touches the outside world -> approval gate
    payment: bool = False        # spends money -> approval + wallet gate
    integration: str = ""        # real API needed for production


WORKFLOWS: tuple[WorkflowSpec, ...] = (
    WorkflowSpec("shopping", "Shopping", "🛍️", "commerce",
                 ("Understand need & budget", "Compare options", "Show best picks", "Checkout after approval"),
                 external=True, payment=True, integration="Merchant/catalog APIs + wallet"),
    WorkflowSpec("flights", "Flights", "✈️", "travel",
                 ("Route & dates", "Search flights", "Compare times/prices", "Book after approval"),
                 external=True, payment=True, integration="Flight inventory API"),
    WorkflowSpec("hotels", "Hotels & stays", "🏨", "travel",
                 ("Place & dates", "Search stays", "Compare total price", "Book after approval"),
                 external=True, payment=True, integration="Lodging APIs"),
    WorkflowSpec("restaurants", "Restaurant booking", "🍽️", "food",
                 ("Cuisine & party size", "Find tables", "Pick time", "Reserve after approval"),
                 external=True, integration="Reservation platforms"),
    WorkflowSpec("food", "Food delivery", "🍔", "food",
                 ("Craving & budget", "Build cart", "Review total", "Order after approval"),
                 external=True, payment=True, integration="Delivery platforms"),
    WorkflowSpec("groceries", "Groceries", "🧺", "food",
                 ("Build list from memory", "Pick store & slot", "Review cart", "Order after approval"),
                 external=True, payment=True, integration="Grocery platforms"),
    WorkflowSpec("travel", "Trip planning", "🗺️", "travel",
                 ("Dates & budget", "Flights + stays", "Day-by-day itinerary", "Bookings after approval"),
                 external=True, payment=True, integration="Travel APIs"),
    WorkflowSpec("documents", "Documents & decks", "📄", "create",
                 ("Outline", "Draft content", "Design & format", "Save to Library"),
                 integration="Document rendering"),
    WorkflowSpec("research", "Research & search", "🔎", "knowledge",
                 ("Frame question", "Search sources", "Cross-check claims", "Cited summary"),
                 external=True, integration="Web search API"),
    WorkflowSpec("image", "Image generation", "🎨", "create",
                 ("Prompt & style", "Generate", "Refine", "Save to Library"),
                 integration="Image model API"),
    WorkflowSpec("video", "Video generation", "🎬", "create",
                 ("Script & scenes", "Generate clips", "Voice + subtitles", "Save to Library"),
                 integration="Video model API"),
    WorkflowSpec("audio", "Voice & audio", "🎙️", "create",
                 ("Script", "Synthesize voice", "Mix & master", "Save to Library"),
                 integration="TTS/audio APIs"),
    WorkflowSpec("messaging", "Messaging", "💬", "comms",
                 ("Pick person & tone", "Draft message", "Your approval", "Send"),
                 external=True, integration="Messaging connectors"),
    WorkflowSpec("calls", "Calls", "📞", "comms",
                 ("Who & why", "Prepare talking points", "Your approval", "Place call"),
                 external=True, integration="Telephony provider"),
    WorkflowSpec("notifications", "Notifications", "🔔", "comms",
                 ("Choose triggers", "Set quiet hours", "Preview", "Activate"),
                 integration="Push (FCM) on Android"),
    WorkflowSpec("wallet", "Wallet & payments", "👛", "commerce",
                 ("Review methods", "Spending limits", "Approve each payment", "Receipts to Library"),
                 external=True, payment=True, integration="Play Billing / payment wallet"),
    WorkflowSpec("browser", "Browser tasks", "🌐", "agent",
                 ("Understand goal", "Browse & act", "Pause at logins/payments", "Report with proof"),
                 external=True, integration="Browser automation"),
    WorkflowSpec("email", "Email", "✉️", "comms",
                 ("Search inbox", "Summarize", "Draft replies", "Send after approval"),
                 external=True, integration="Gmail connector"),
    WorkflowSpec("calendar", "Calendar", "📅", "agent",
                 ("Check availability", "Find slot", "Draft invite", "Create after approval"),
                 external=True, integration="Calendar connector"),
    WorkflowSpec("music", "Music", "🎵", "media",
                 ("Mood & taste", "Build playlist", "Play", "Save to library"),
                 external=True, integration="Music connector"),
    WorkflowSpec("social", "Social posting", "📸", "media",
                 ("Draft post", "Design media", "Your approval", "Publish"),
                 external=True, integration="Social connectors"),
    WorkflowSpec("files", "Files & drive", "📁", "knowledge",
                 ("Search files", "Summarize", "Organize", "Share after approval"),
                 external=True, integration="Drive connector"),
    WorkflowSpec("health", "Health & fitness", "💚", "life",
                 ("Review activity/sleep", "Spot patterns", "Plan next step", "Daily check-in"),
                 integration="Health Connect / HealthKit"),
    WorkflowSpec("finance", "Money & budget", "💰", "life",
                 ("Review spending", "Budget check", "Savings plan", "Weekly report"),
                 integration="Banking/finance APIs"),
    WorkflowSpec("learning", "Learning & study", "📚", "life",
                 ("Goal & level", "Study plan", "Practice & quiz", "Track progress"),
                 integration="Content providers"),
    WorkflowSpec("home", "Smart home", "🏠", "life",
                 ("Pick device/routine", "Check state", "Your approval", "Confirm change"),
                 external=True, integration="Home platform APIs"),
)


@dataclass
class WorkflowRun:
    id: str
    spec: WorkflowSpec
    request: str
    phase: TaskPhase = TaskPhase.QUEUED
    step_index: int = 0
    approved: bool = False
    result: str = ""

    @property
    def needs_approval(self) -> bool:
        return (self.spec.external or self.spec.payment) and not self.approved

    def approve(self) -> None:
        self.approved = True
        if self.phase is TaskPhase.WAITING_APPROVAL:
            self.phase = TaskPhase.RUNNING

    def advance(self) -> TaskPhase:
        """Offline simulation. External/payment steps pause for approval and
        never fake a real booking, order, send, or charge."""
        if self.phase in (TaskPhase.DONE, TaskPhase.FAILED):
            return self.phase
        if self.needs_approval and self.step_index >= len(self.spec.steps) - 1:
            self.phase = TaskPhase.WAITING_APPROVAL
            return self.phase
        self.phase = TaskPhase.RUNNING
        self.step_index += 1
        if self.step_index >= len(self.spec.steps):
            self.phase = TaskPhase.DONE
            self.result = (f"Demo complete for “{self.request}”. "
                           f"Production needs: {self.spec.integration or 'no external API'}. "
                           "No real order/booking/message/charge was made.")
        return self.phase


class WorkflowEngine:
    def __init__(self) -> None:
        self.specs = {w.kind: w for w in WORKFLOWS}
        self.runs: list[WorkflowRun] = []

    def catalog(self, category: str | None = None) -> list[WorkflowSpec]:
        items = list(self.specs.values())
        return [w for w in items if category is None or w.category == category]

    def start(self, kind: str, request: str) -> WorkflowRun:
        run = WorkflowRun(_id(), self.specs[kind], request.strip() or self.specs[kind].name)
        self.runs.insert(0, run)
        return run
