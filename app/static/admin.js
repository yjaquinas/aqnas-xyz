/**
 * AQNAS Admin Board — Drag-and-drop + HTMX wiring
 */
(function () {
  "use strict";

  // Initialize SortableJS on each column's card container
  document.querySelectorAll(".admin-column__cards").forEach(function (el) {
    new Sortable(el, {
      group: "board",
      animation: 150,
      ghostClass: "sortable-ghost",
      dragClass: "sortable-drag",
      onEnd: function (evt) {
        var cardEl = evt.item;
        var id = cardEl.getAttribute("data-id");
        var column = evt.to.closest(".admin-column");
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
    document.querySelectorAll(".admin-column").forEach(function (col) {
      var cards = col.querySelector(".admin-column__cards");
      var empty = col.querySelector(".admin-column__empty");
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
})();
