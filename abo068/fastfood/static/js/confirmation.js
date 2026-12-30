/* Confetti burst for the order confirmation page. */

(function () {
    "use strict";

    const canvas = document.getElementById("confettiCanvas");
    if (!canvas) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const context = canvas.getContext("2d");
    const colours = ["#F25C05", "#111827", "#1E8E4E", "#FFC72C", "#FF8A3D", "#FFFFFF"];
    let width = 0;
    let height = 0;
    let particles = [];
    let animationFrame = null;
    let startedAt = 0;

    function resize() {
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = width * ratio;
        canvas.height = height * ratio;
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        context.setTransform(ratio, 0, 0, ratio, 0, 0);
    }

    function createParticles() {
        particles = [];
        const count = width < 640 ? 70 : 120;
        for (let index = 0; index < count; index += 1) {
            particles.push({
                x: width / 2 + (Math.random() - 0.5) * width * 0.4,
                y: height * 0.28 + (Math.random() - 0.5) * 80,
                vx: (Math.random() - 0.5) * 10,
                vy: Math.random() * -8 - 3,
                gravity: 0.16 + Math.random() * 0.12,
                size: 4 + Math.random() * 7,
                rotation: Math.random() * Math.PI * 2,
                spin: (Math.random() - 0.5) * 0.28,
                colour: colours[Math.floor(Math.random() * colours.length)],
                life: 0,
                maxLife: 100 + Math.random() * 80
            });
        }
    }

    function draw(now) {
        if (!startedAt) startedAt = now;
        const elapsed = now - startedAt;
        context.clearRect(0, 0, width, height);

        particles.forEach((particle) => {
            particle.life += 1;
            particle.x += particle.vx;
            particle.y += particle.vy;
            particle.vy += particle.gravity;
            particle.vx *= 0.995;
            particle.rotation += particle.spin;

            const alpha = Math.max(0, 1 - Math.max(0, elapsed - 1300) / 1800);
            context.save();
            context.globalAlpha = alpha;
            context.translate(particle.x, particle.y);
            context.rotate(particle.rotation);
            context.fillStyle = particle.colour;
            context.fillRect(
                -particle.size / 2,
                -particle.size / 4,
                particle.size,
                particle.size / 2
            );
            context.restore();
        });

        if (elapsed < 3200 && particles.some((particle) => particle.y < height + 30)) {
            animationFrame = requestAnimationFrame(draw);
        } else {
            context.clearRect(0, 0, width, height);
            cancelAnimationFrame(animationFrame);
        }
    }

    function burst() {
        resize();
        createParticles();
        startedAt = 0;
        cancelAnimationFrame(animationFrame);
        animationFrame = requestAnimationFrame(draw);
    }

    window.addEventListener("resize", () => {
        if (particles.length) resize();
    }, { passive: true });

    window.setTimeout(burst, 280);
})();
