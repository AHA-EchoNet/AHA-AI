"""Explicit, bounded, in-memory conversation facts. No automatic extraction or disk I/O."""
from dataclasses import dataclass
import unicodedata

MAX_EVENTS=256
MAX_VALUE=1000
MAX_KEY=120


def checked(value,limit):
    if not isinstance(value,str):
        raise ValueError("Text required")
    value=unicodedata.normalize("NFC",value).strip()
    if not value or len(value)>limit or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid memory text")
    return value


def key_for(subject,field):
    return (checked(subject,MAX_KEY).casefold(),checked(field,MAX_KEY).casefold())


@dataclass(frozen=True)
class Event:
    turn: int
    subject: str
    field: str
    value: str
    source_excerpt: str
    previous_turn: int | None


class ConversationMemory:
    """One instance per conversation. No model or global memory involved."""
    def __init__(self):
        self._events={}
        self._next_turn=1

    def remember(self,subject,field,value,source_excerpt,*,confirmed=False,replace=False):
        if confirmed is not True:
            raise ValueError("Explicit user confirmation required")
        if type(replace) is not bool:
            raise ValueError("Replacement flag must be boolean")
        subject,field=checked(subject,MAX_KEY),checked(field,MAX_KEY)
        key=key_for(subject,field)
        value=checked(value,MAX_VALUE)
        excerpt=checked(source_excerpt,MAX_VALUE)
        if value.casefold() not in excerpt.casefold():
            raise ValueError("Value must occur in supplied excerpt")
        history=self._events.get(key,[])
        if history:
            previous=history[-1]
            if previous.value==value:
                return {"status":"unchanged","turn":previous.turn}
            if not replace:
                return {"status":"needs_confirmation","current_turn":previous.turn}
        elif replace:
            return {"status":"not_found"}
        if sum(map(len,self._events.values()))>=MAX_EVENTS:
            return {"status":"capacity_reached"}
        event=Event(self._next_turn,subject,field,value,excerpt,
                    history[-1].turn if history else None)
        self._events.setdefault(key,[]).append(event)
        self._next_turn+=1
        return {"status":"corrected" if replace else "remembered","turn":event.turn}

    def recall(self,subject,field,when="current"):
        if when not in ("current","original"):
            raise ValueError("Unknown temporal selector")
        history=self._events.get(key_for(subject,field),[])
        if not history:
            return {"status":"not_found","value":None}
        event=history[-1] if when=="current" else history[0]
        return {"status":"recorded_user_statement","value":event.value,
                "turn":event.turn,"source_excerpt":event.source_excerpt,
                "superseded":event is not history[-1],
                "warning":"Recorded statement, not independently verified fact."}

    def history(self,subject,field):
        return [{"turn":e.turn,"value":e.value,"source_excerpt":e.source_excerpt,
                 "previous_turn":e.previous_turn,"superseded":i<len(events)-1}
                for events in [self._events.get(key_for(subject,field),[])]
                for i,e in enumerate(events)]

    def forget(self,subject,field):
        key=key_for(subject,field)
        removed=self._events.pop(key,[])
        return {"status":"removed_from_session" if removed else "not_found",
                "entries":len(removed)}

    def clear(self):
        self._events.clear()
        self._next_turn=1
