/* Nova AI — floating assistant character.
   Talks to /api/assistant (a small rule-based responder in app.py).
   To make this fully generative, swap the fetch below for a call to your own
   backend endpoint that forwards to the Anthropic Messages API with a
   server-held key — never call the API directly from this client file. */

document.addEventListener("DOMContentLoaded", () => {
  const orbButton = document.getElementById("aiOrbButton");
  const panel = document.getElementById("aiPanel");
  const closeBtn = document.getElementById("aiClose");
  const form = document.getElementById("aiForm");
  const input = document.getElementById("aiInput");
  const messages = document.getElementById("aiMessages");
  if (!orbButton || !panel) return;

  // idle pulse on the orb ring
  gsap.to("#aiOrbButton .ai-orb-ring", {
    scale: 1.25, opacity: 0, duration: 1.8, repeat: -1, ease: "power1.out",
  });

  let open = false;
  function togglePanel(force) {
    open = typeof force === "boolean" ? force : !open;
    panel.classList.toggle("open", open);
    if (open) {
      gsap.fromTo(panel, { y: 16, opacity: 0, scale: 0.97 },
        { y: 0, opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" });
      input.focus();
    }
  }

  orbButton.addEventListener("click", () => togglePanel());
  closeBtn.addEventListener("click", () => togglePanel(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") togglePanel(false); });

  function addMessage(text, who) {
    const el = document.createElement("div");
    el.className = `ai-message ${who}`;
    el.textContent = text;
    messages.appendChild(el);
    messages.scrollTop = messages.scrollHeight;
    gsap.from(el, { opacity: 0, y: 8, duration: 0.3, ease: "power2.out" });
    return el;
  }

  function addTyping() {
    const el = document.createElement("div");
    el.className = "ai-message bot typing";
    el.innerHTML = "<span></span><span></span><span></span>";
    messages.appendChild(el);
    messages.scrollTop = messages.scrollHeight;
    return el;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    addMessage(text, "user");
    input.value = "";

    const typingEl = addTyping();
    try {
      const res = await fetch("/api/assistant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      typingEl.remove();
      addMessage(data.reply || "I didn't quite catch that.", "bot");
    } catch (err) {
      typingEl.remove();
      addMessage("I'm having trouble connecting right now.", "bot");
    }
  });
});
