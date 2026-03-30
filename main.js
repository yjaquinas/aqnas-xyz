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

  /* --- Floating nav --- */
  const nav = document.getElementById('nav');
  if (!nav) return;

  function getNavHeight() {
    return nav.offsetHeight;
  }

  /* Hero scroll hint */
  const scrollHint = document.querySelector('.hero__scroll-hint');
  if (scrollHint) {
    scrollHint.addEventListener('click', (e) => {
      e.preventDefault();
      const hunt = document.getElementById('hunt');
      if (hunt) {
        window.scrollTo({ top: hunt.offsetTop - getNavHeight(), behavior: 'smooth' });
      }
    });
  }

  /* Nav link clicks — scroll-margin-top handles offset via CSS */
  nav.querySelectorAll('.nav__link[href^="#"]').forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const target = document.querySelector(link.getAttribute('href'));
      if (target) {
        target.scrollIntoView({ behavior: 'smooth' });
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
    { rootMargin: '-20% 0px -60% 0px' }
  );
  sections.forEach((s) => sectionObserver.observe(s));
})();
