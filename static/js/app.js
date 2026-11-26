
/* ==========================================
   AGRIPREDICT - MAIN JAVASCRIPT
   Smart Agriculture Intelligence
========================================== */

document.addEventListener("DOMContentLoaded", function () {

    // ======================================
    // 1. THEME MANAGEMENT
    // ======================================

    const themeToggle = document.getElementById("themeToggle");
    const themeSelect = document.getElementById("themeSelect");

    function applyTheme(theme) {
        document.body.classList.toggle(
            "dark-theme",
            theme === "dark"
        );

        localStorage.setItem("agripredictTheme", theme);

        if (themeSelect) {
            themeSelect.value = theme;
        }
    }

    // Load saved theme
    const savedTheme =
        localStorage.getItem("agripredictTheme") || "light";

    applyTheme(savedTheme);

    // Header theme button
    if (themeToggle) {
        themeToggle.addEventListener("click", function () {

            const isDark =
                document.body.classList.contains("dark-theme");

            applyTheme(isDark ? "light" : "dark");

        });
    }

    // Settings page theme selection
    if (themeSelect) {
        themeSelect.addEventListener("change", function () {
            applyTheme(this.value);
        });
    }


    // ======================================
    // 2. BUTTON ANIMATION
    // ======================================

    document.querySelectorAll("button").forEach(button => {

        button.addEventListener("click", function () {

            if (this.disabled) return;

            this.style.transform = "scale(0.97)";

            setTimeout(() => {
                this.style.transform = "";
            }, 150);

        });

    });


    // ======================================
    // 3. CARD REVEAL ANIMATION
    // ======================================

    const cards = document.querySelectorAll(".card, .stat-card");

    if ("IntersectionObserver" in window) {

        const observer = new IntersectionObserver(
            function (entries) {

                entries.forEach(entry => {

                    if (entry.isIntersecting) {
                        entry.target.classList.add("visible");
                        observer.unobserve(entry.target);
                    }

                });

            },
            { threshold: 0.08 }
        );

        cards.forEach(card => {
            observer.observe(card);
        });

    } else {

        cards.forEach(card => {
            card.classList.add("visible");
        });

    }


    // ======================================
    // 4. CURRENT YEAR IN FOOTER
    // ======================================

    const yearElement = document.getElementById("currentYear");

    if (yearElement) {
        yearElement.textContent = new Date().getFullYear();
    }


    // ======================================
    // 5. NUMBER INPUT VALIDATION
    // ======================================

    document.querySelectorAll('input[type="number"]').forEach(input => {

        input.addEventListener("input", function () {

            if (this.value !== "" && !Number.isFinite(Number(this.value))) {
                this.setCustomValidity("Please enter a valid number.");
            } else {
                this.setCustomValidity("");
            }

        });

    });


    // ======================================
    // 6. NAVIGATION ACTIVE STATE
    // ======================================

    const currentPath = window.location.pathname;

    document.querySelectorAll(".nav-link").forEach(link => {

        const linkPath = new URL(link.href).pathname;

        if (
            linkPath === currentPath ||
            (currentPath === "/" && linkPath === "/")
        ) {
            link.classList.add("active");
        }

    });


    console.log("AgriPredict JavaScript loaded successfully.");

});
