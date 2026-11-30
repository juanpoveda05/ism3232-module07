# keyword_model.py
# Author: Juan Poveda


class KeywordModel:
    """A stand-in model that decides with keyword rules. It needs no AI."""

    def decide(self, instructions, history, tools):
        """Return a reply or a tool request, based on the last message."""
        last = history[-1]
        if last["role"] == "tool":
            return {"text": last["content"]}
        text = last["content"].lower()
        if "ticket" in text:
            return {
                "tool": "look_up_ticket",
                "arguments": {"ticket_id": last["content"]},
            }
        if "who has" in text or "device" in text:
            return {
                "tool": "who_has_device",
                "arguments": {"asset_tag": last["content"]},
            }
        if "hello" in text:
            return {"text": "Hello! How can I help you today?"}
        return {
            "text": "I'm not sure how to help with that. "
            "I can check a ticket or who has a device."
        }
