/* AQNAS — Nav + scroll reveal */

(function () {
  /* --- Scroll reveal for problem cards --- */
  const cards = document.querySelectorAll('.problem-card');
  if (cards.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    cards.forEach((card, i) => {
      card.style.transitionDelay = `${i * 100}ms`;
      observer.observe(card);
    });
  }

  /* --- Floating nav: show as soon as user scrolls down --- */
  const nav = document.getElementById('nav');
  if (!nav) return;

  /* Scroll hint */
  const scrollHint = document.querySelector('.hero__scroll-hint');
  if (scrollHint) {
    scrollHint.addEventListener('click', (e) => {
      e.preventDefault();
      const hunt = document.getElementById('hunt');
      if (hunt) {
        window.scrollTo({ top: hunt.offsetTop - nav.offsetHeight, behavior: 'smooth' });
      }
    });
  }

  /* Show nav on scroll */
  window.addEventListener('scroll', () => {
    nav.classList.toggle('is-visible', window.scrollY > 0);
  }, { passive: true });

  /* Nav link clicks with offset */
  const navHeight = nav.offsetHeight;
  nav.querySelectorAll('.nav__link[href^="#"]').forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const target = document.querySelector(link.getAttribute('href'));
      if (target) {
        window.scrollTo({ top: target.offsetTop - navHeight, behavior: 'smooth' });
      }
    });
  });

  /* Active nav link based on visible section */
  const sections = document.querySelectorAll('.section[id]');
  const navLinks = document.querySelectorAll('.nav__link[data-section]');

  const sectionObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          navLinks.forEach((link) => {
            link.classList.toggle('is-active', link.dataset.section === id);
          });
        }
      });
    },
    { threshold: 0.3 }
  );
  sections.forEach((s) => sectionObserver.observe(s));
})();
