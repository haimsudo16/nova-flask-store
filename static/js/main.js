/* Nova — motion & interaction layer
   Built with GSAP + ScrollTrigger. (Framer Motion is a React-only library and
   doesn't apply to a server-rendered Flask/Jinja stack, so GSAP is the
   equivalent tool here — same class of orchestrated, physics-based motion.) */

document.addEventListener("DOMContentLoaded", () => {
  gsap.registerPlugin(ScrollTrigger);

  /* ---------------------------------------------------------------- hero */
  const heroTimeline = gsap.timeline({ defaults: { ease: "power3.out" } });
  heroTimeline
    .from(".hero-orb.orb-a", { opacity: 0, scale: 0.6, duration: 1.2 })
    .from(".hero-orb.orb-b", { opacity: 0, scale: 0.6, duration: 1.2 }, "<0.1")
    .from("[data-reveal]", { y: 26, opacity: 0, duration: 0.8, stagger: 0.12 }, "-=0.8");

  gsap.to(".hero-orb.orb-a", { y: 30, x: 10, duration: 6, repeat: -1, yoyo: true, ease: "sine.inOut" });
  gsap.to(".hero-orb.orb-b", { y: -24, x: -14, duration: 7, repeat: -1, yoyo: true, ease: "sine.inOut" });

  /* --------------------------------------------------------- scroll reveal */
  document.querySelectorAll(".reveal-grid .product-card").forEach((card, i) => {
    gsap.to(card, {
      opacity: 1, y: 0, duration: 0.7, ease: "power3.out",
      delay: (i % 4) * 0.06,
      scrollTrigger: { trigger: card, start: "top 90%", once: true },
    });
  });

  gsap.utils.toArray(".about-item").forEach((el) => {
    gsap.from(el, {
      opacity: 0, y: 24, duration: 0.7, ease: "power3.out",
      scrollTrigger: { trigger: el, start: "top 88%", once: true },
    });
  });

  /* ------------------------------------------------------------- header */
  const header = document.getElementById("siteHeader");
  if (header) {
    ScrollTrigger.create({
      start: 40, end: 99999,
      onUpdate: (self) => {
        header.style.boxShadow = self.progress > 0 || window.scrollY > 40
          ? "0 10px 30px rgba(0,0,0,0.35)" : "none";
      },
    });
  }

  /* --------------------------------------------------------- cursor glow */
  const glow = document.getElementById("cursorGlow");
  if (glow && window.matchMedia("(pointer: fine)").matches) {
    window.addEventListener("mousemove", (e) => {
      gsap.to(glow, { x: e.clientX, y: e.clientY, opacity: 1, duration: 0.5, ease: "power2.out" });
    });
    window.addEventListener("mouseleave", () => gsap.to(glow, { opacity: 0, duration: 0.4 }));
  }

  /* ------------------------------------------------- add-to-cart (AJAX) */
  const cartBadge = document.getElementById("cartBadge");
  document.querySelectorAll(".add-form, .pd-add-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = form.querySelector("button[type=submit]");
      const originalLabel = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Adding…";

      try {
        const res = await fetch(form.action, {
          method: "POST",
          headers: { "X-Requested-With": "fetch" },
          body: new FormData(form),
        });
        const data = await res.json();
        if (data.ok && cartBadge) {
          cartBadge.textContent = data.cart_count;
          gsap.fromTo(cartBadge, { scale: 1.6 }, { scale: 1, duration: 0.4, ease: "back.out(3)" });
        }
        btn.textContent = "Added ✓";
        gsap.fromTo(btn, { scale: 0.96 }, { scale: 1, duration: 0.3, ease: "back.out(3)" });
      } catch (err) {
        btn.textContent = "Try again";
      } finally {
        setTimeout(() => { btn.disabled = false; btn.textContent = originalLabel; }, 1400);
      }
    });
  });

  /* ------------------------------------------------------ flash toasts */
  document.querySelectorAll(".flash").forEach((el, i) => {
    setTimeout(() => {
      gsap.to(el, { opacity: 0, x: 30, duration: 0.4, onComplete: () => el.remove() });
    }, 3200 + i * 300);
  });
});
