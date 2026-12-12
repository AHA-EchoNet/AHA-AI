"""Local per-tab memory sessions. Tokens are never stored on disk."""
import secrets
import time
from conversation_memory import ConversationMemory

MAX_SESSIONS=16
IDLE_SECONDS=1800


class MemorySessions:
    def __init__(self,clock=time.monotonic):
        self.sessions={}
        self.focus={}
        self.clock=clock

    def expire(self):
        now=self.clock()
        for token,(last,memory) in list(self.sessions.items()):
            if now-last>=IDLE_SECONDS:
                memory.clear()
                del self.sessions[token]
                self.focus.pop(token,None)

    def operate(self,data):
        self.expire()
        if not isinstance(data,dict):
            raise ValueError("Invalid request")
        action=data.get("action")
        if action=="open" and set(data)=={"action"}:
            if len(self.sessions)>=MAX_SESSIONS:
                return {"status":"session_capacity"}
            token=secrets.token_urlsafe(32)
            self.sessions[token]=(self.clock(),ConversationMemory())
            return {"status":"opened","session":token}
        fields={
            "save":{"subject","field","value","source_excerpt","confirmed","replace"},
            "recall":{"subject","field","when"},
            "history":{"subject","field"},
            "forget":{"subject","field","confirmed"},
            "close":set(),
        }
        if not isinstance(action,str) or action not in fields or set(data)!={"action","session"}|fields[action]:
            raise ValueError("Invalid action fields")
        token=data["session"]
        if not isinstance(token,str) or token not in self.sessions:
            return {"status":"session_missing"}
        _,mem=self.sessions[token]
        self.sessions[token]=(self.clock(),mem)
        if action=="close":
            mem.clear()
            del self.sessions[token]
            self.focus.pop(token,None)
            return {"status":"closed"}
        subject,field=data["subject"],data["field"]
        if action=="save":
            result=mem.remember(subject,field,data["value"],data["source_excerpt"],
                                confirmed=data["confirmed"],replace=data["replace"])
            if result["status"] in ("remembered","corrected"):
                self.focus.pop(token,None)
            return result
        if action=="recall":
            return mem.recall(subject,field,data["when"])
        if action=="history":
            return {"status":"history","events":mem.history(subject,field)}
        if data["confirmed"] is not True:
            raise ValueError("Explicit deletion confirmation required")
        result=mem.forget(subject,field)
        self.focus.pop(token,None)
        return result


    def answer(self,query):
        if not isinstance(query,dict) or set(query)!={"session","subject","field","when"}:
            raise ValueError("Explicit memory selector required")
        result=self.operate({"action":"recall",**query})
        base={"answer":None,"evidence":[],"answer_origin":"session_memory"}
        if result["status"]=="session_missing":
            return {**base,"status":"memory_session_missing",
                    "message":"Hukommelsesøkten er ikke tilgjengelig."}
        if result["status"]=="not_found":
            self.focus.pop(query["session"],None)
            return {**base,"status":"memory_not_found",
                    "message":"Ingen bekreftet opplysning er registrert for dette emnet."}
        if result["status"]!="recorded_user_statement":
            raise ValueError("Unexpected memory status")
        token=query["session"]
        anchor=secrets.token_urlsafe(24)
        self.focus[token]=(anchor,query["subject"],query["field"])
        return {**base,"status":"memory_answer","answer":result["value"],"context_anchor":anchor,
                "message":"Dette er en opplysning du registrerte i denne økten, ikke et verifisert faktum.",
                "memory":{"subject":query["subject"],"field":query["field"],
                          "when":query["when"],"turn":result["turn"],
                          "source_excerpt":result["source_excerpt"],
                          "superseded":result["superseded"]}}


    def followup(self,query):
        """Explicitly reuse the most recent successful memory answer, not arbitrary chat."""
        self.expire()
        if not isinstance(query,dict) or set(query)!={"session","anchor","question"}:
            raise ValueError("Explicit follow-up selector required")
        token,anchor,question=(query[k] for k in ("session","anchor","question"))
        if any(not isinstance(v,str) for v in (token,anchor,question)) or len(question)>2000:
            raise ValueError("Invalid follow-up")
        base={"answer":None,"evidence":[],"answer_origin":"session_memory"}
        if token not in self.sessions:
            return {**base,"status":"memory_session_missing","message":"Hukommelsesøkten er ikke tilgjengelig."}
        focus=self.focus.get(token)
        if focus is None or anchor!=focus[0]:
            return {**base,"status":"context_stale","message":"Velg en ny hukommelsesopplysning før du følger opp."}
        q=" ".join(question.casefold().strip().rstrip("?! .").split())
        current={"hva er det nå","hva er gjeldende","hva gjelder nå"}
        original={"hva var det opprinnelig","hva var det før","hva var den opprinnelige verdien"}
        if q not in current|original:
            return {**base,"status":"context_clarify","message":"Velg gjeldende eller opprinnelig verdi, eller still et nytt fagspørsmål."}
        return self.answer(dict(session=token,subject=focus[1],field=focus[2],
                                when="current" if q in current else "original"))
