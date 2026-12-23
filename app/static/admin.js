/**
 * AQNAS Admin Board — Drag-and-drop + HTMX wiring
 */
(function () {
  "use strict";

  var createForm = document.getElementById("create-problem-form");
  createForm.addEventListener("htmx:afterRequest", function (event) {
    if (event.detail.successful) {
      createForm.reset();
    }
  });

  // Initialize SortableJS on each column's card container
  ["gap-cards", "forge-cards", "strike-cards"].forEach(function (id) {
    var el = document.getElementById(id);
    if (!el) return;
    new Sortable(el, {
      group: "board",
      animation: 150,
      ghostClass: "sortable-ghost",
      dragClass: "sortable-drag",
      onEnd: function (evt) {
        var cardEl = evt.item;
        var id = cardEl.getAttribute("data-id");
        var column = evt.to.closest("[data-status]");
        var newStatus = column.getAttribute("data-status");
        var sortOrder = Array.from(evt.to.children).indexOf(cardEl);

        fetch("/admin/problems/" + id + "/move", {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            "HX-Request": "true",
          },
          body: JSON.stringify({ status: newStatus, sort_order: sortOrder }),
        }).then(function (res) {
          if (!res.ok) {
            console.error("Move failed:", res.status);
          }
        });

        // Manage empty states
        updateEmptyStates();
      },
    });
  });

  function updateEmptyStates() {
    document.querySelectorAll("[data-status]").forEach(function (col) {
      var cards = col.querySelector("[id$='-cards']");
      var empty = col.querySelector("[data-empty]");
      if (cards && cards.children.length > 0) {
        if (empty) empty.style.display = "none";
      } else {
        if (empty) empty.style.display = "";
      }
    });
  }

  // After HTMX swaps (new card created or card deleted), update empty states
  document.body.addEventListener("htmx:afterSwap", function () {
    updateEmptyStates();
  });

  // Initial state
  updateEmptyStates();

  // Close modals on backdrop click
  document.addEventListener("click", function (e) {
    if (e.target.tagName === "DIALOG") {
      e.target.close();
    }
  });
})();
