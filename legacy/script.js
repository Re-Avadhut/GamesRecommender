// Wait for DOM to fully load before executing script
document.addEventListener("DOMContentLoaded", function () {
    const mainContent = document.getElementById("main-content");
    const loadingOverlay = document.getElementById("loading");
    const detectBtn = document.getElementById("detect-btn");
    const gamesContainer = document.getElementById("games-container");
    const modal = document.getElementById("modal");
    const closeModal = document.getElementById("close-modal");

    let userSpecs = {
        cores: 0,
        gpu: "Unknown GPU",
        ram: 0,
        os: "Unknown"
    };

    let allGames = [];

    // Hide loading overlay and show main content
    function finishLoading() {
        loadingOverlay.classList.add("hidden");
        mainContent.classList.remove("hidden");
    }

    // Detect CPU cores using navigator.hardwareConcurrency
    function getCPUCores() {
        return navigator.hardwareConcurrency || 4;
    }

    // Detect OS using navigator.userAgent
    function getOS() {
        const ua = navigator.userAgent;
        if (ua.includes("Win")) return "Windows";
        if (ua.includes("Mac")) return "MacOS";
        if (ua.includes("Linux")) return "Linux";
        return "Other";
    }

    // Detect RAM using navigator.deviceMemory (in GB) if available
    function getRAM() {
        if (navigator.deviceMemory) {
            return navigator.deviceMemory;
        }
        if (performance.memory && performance.memory.jsHeapSizeLimit) {
            return Math.round(performance.memory.jsHeapSizeLimit / (1024 * 1024 * 1024));
        }
        return 4;
    }

    // Detect GPU using WebGL if possible
    function getGPU() {
        try {
            const canvas = document.createElement("canvas");
            canvas.width = 1;
            canvas.height = 1;
            const gl = canvas.getContext("webgl") || canvas.getContext("experimental-webgl");
            if (gl) {
                const debugInfo = gl.getExtension("WEBGL_debug_renderer_info");
                if (debugInfo) {
                    const renderer = gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL);
                    return renderer || "Unknown GPU";
                }
            }
        } catch (e) {
            console.warn("Could not detect GPU:", e);
        }
        return "Software Rasterizer";
    }

    // Main detection function
    function detectHardware() {
        userSpecs.cores = getCPUCores();
        userSpecs.os = getOS();
        userSpecs.ram = getRAM();
        userSpecs.gpu = getGPU();

        document.getElementById("cpu-cores").textContent = userSpecs.cores;
        document.getElementById("gpu-model").textContent = userSpecs.gpu;
        document.getElementById("ram").textContent = userSpecs.ram + " GB";
        document.getElementById("os").textContent = userSpecs.os;
    }

    // Load games data from JSON file
    function loadGames() {
        fetch("games.json")
            .then((response) => response.json())
            .then((games) => {
                allGames = games;
                recommendGames();
            })
            .catch((err) => {
                console.error("Failed to load games.json:", err);
            });
    }

    // Recommendation scoring logic
    function recommendGames() {
        const scoredGames = allGames.map((game) => {
            let score = 0;
            const matches = [];

            if (userSpecs.cores >= game.minCores) {
                score += 1;
                matches.push(`CPU Cores: ${userSpecs.cores} >= ${game.minCores}`);
            }

            const gpuLower = userSpecs.gpu.toLowerCase();
            const gpuTokenLower = game.minGpuToken.toLowerCase();
            if (gpuLower.includes(gpuTokenLower)) {
                score += 1;
                matches.push(`GPU: ${userSpecs.gpu} includes "${game.minGpuToken}"`);
            }

            if (userSpecs.ram >= game.minRam) {
                score += 1;
                matches.push(`RAM: ${userSpecs.ram} GB >= ${game.minRam} GB`);
            }

            const osMatch = userSpecs.os.toLowerCase().includes(game.minOs.toLowerCase()) ||
                           game.minOs.toLowerCase().includes(userSpecs.os.toLowerCase());
            if (osMatch) {
                score += 1;
                matches.push(`OS: ${userSpecs.os} matches "${game.minOs}"`);
            }

            return { ...game, score, matches };
        });

        // Filter out games with 0 matches and sort by score (high → low)
        const recommended = scoredGames
            .filter((g) => g.score > 0)
            .sort((a, b) => b.score - a.score || a.title.localeCompare(b.title));

        renderGames(recommended);
    }

    // Render game recommendations in the UI
    function renderGames(games) {
        if (games.length === 0) {
            gamesContainer.innerHTML = '<p class="no-results">No games found that match your PC specs.</p>';
            return;
        }

        gamesContainer.innerHTML = games
            .map((game) => `
            <div class="game-card" onclick="showModal(${JSON.stringify(game).replace(/"/g, '&quot;')})">
                <div class="game-image" style="background-image: url('${game.image}')"></div>
                <div class="game-info">
                    <h3 class="game-title">${game.title}</h3>
                    <span class="game-tag">Score: ${game.score}/4</span>
                    <p class="game-desc">${game.description.slice(0, 80)}...</p>
                </div>
            </div>
            `)
            .join("");
    }

    // Show modal with game details
    window.showModal = function (game) {
        document.getElementById("modal-title").textContent = game.title;
        document.getElementById("modal-image").src = game.image;
        document.getElementById("modal-description").textContent = game.description;

        const detailsDiv = document.getElementById("modal-details");
        detailsDiv.innerHTML = `
            <h4>Minimum Requirements:</h4>
            <ul class="requirements-list">
                <li>CPU Cores: ${game.minCores}</li>
                <li>GPU: ${game.minGpuToken}</li>
                <li>RAM: ${game.minRam} GB</li>
                <li>OS: ${game.minOs}</li>
            </ul>
            <h4>Your Specs vs Recommended:</h4>
            <ul class="specs-vs">
                <li>CPU Cores: ${userSpecs.cores} / ${game.minCores} required</li>
                <li>GPU: ${userSpecs.gpu}</li>
                <li>RAM: ${userSpecs.ram} GB / ${game.minRam} GB required</li>
                <li>OS: ${userSpecs.os} / ${game.minOs} required</li>
            </ul>
            <p class="score-info">Match Score: ${game.score}/4 — ${game.matches.length} requirements met</p>
        `;

        modal.classList.remove("hidden");
    };

    // Close modal
    closeModal.addEventListener("click", function () {
        modal.classList.add("hidden");
    });

    // Also close modal when clicking outside content
    modal.addEventListener("click", function (e) {
        if (e.target === modal) {
            modal.classList.add("hidden");
        }
    });

    // Detect button reload
    detectBtn.addEventListener("click", function () {
        detectHardware();
        recommendGames();
    });

    // Initial run: detect and recommend
    detectHardware();
    loadGames();
    finishLoading();
});