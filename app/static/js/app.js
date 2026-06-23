document.addEventListener("DOMContentLoaded", () => {

    console.log("Aegis UI Loaded");

    const navbar = document.querySelector(".navbar");

    window.addEventListener("scroll", () => {

        if (window.scrollY > 20) {

            navbar.classList.add("shadow");

        } else {

            navbar.classList.remove("shadow");

        }

    });

    const searchBox = document.querySelector(".search-box input");

    if (searchBox) {

        searchBox.addEventListener("focus", function () {

            this.parentElement.classList.add("shadow");

        });

        searchBox.addEventListener("blur", function () {

            this.parentElement.classList.remove("shadow");

        });

    }

    document.querySelectorAll(".product-card").forEach(card => {

        card.addEventListener("mouseenter", () => {

            card.style.transition = ".25s";

        });

    });

});