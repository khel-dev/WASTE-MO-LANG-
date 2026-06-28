// Friendly class names, messages, and icons for each model label.
const wasteInfo = {
    plastic_bottle: {
        name: "Plastic Bottle",
        icon: "🧴",
        message: "Nice catch! Plastic bottles usually belong with recyclable plastics.",
    },
    carton_brick: {
        name: "Carton Brick",
        icon: "🥤",
        message: "This looks like a carton brick. Keep it clean and dry before sorting.",
    },
    metal_packaging: {
        name: "Metal Packaging",
        icon: "🥫",
        message: "Metal packaging can often be recycled after removing food residue.",
    },
    household_waste: {
        name: "Household Waste",
        icon: "🗑",
        message: "This one is best handled as household waste if it cannot be recycled.",
    },
    paper_cardboard: {
        name: "Paper/Cardboard",
        icon: "📄",
        message: "Paper and cardboard are recycling heroes when they stay clean and dry.",
    },
    glass: {
        name: "Glass",
        icon: "🍾",
        message: "Glass can be recycled many times. Place it in the glass bin carefully.",
    },
};

const uploadForm = document.querySelector("#uploadForm");
const fileInput = document.querySelector("#fileInput");
const dropZone = document.querySelector("#dropZone");
const dropTitle = document.querySelector("#dropTitle");
const previewWrap = document.querySelector("#previewWrap");
const previewImage = document.querySelector("#previewImage");
const classifyBtn = document.querySelector("#classifyBtn");
const errorMessage = document.querySelector("#errorMessage");

const idleState = document.querySelector("#idleState");
const loadingState = document.querySelector("#loadingState");
const resultState = document.querySelector("#resultState");
const resultBadge = document.querySelector("#resultBadge");
const predictionName = document.querySelector("#predictionName");
const friendlyMessage = document.querySelector("#friendlyMessage");
const confidenceText = document.querySelector("#confidenceText");
const confidenceBar = document.querySelector("#confidenceBar");
const okBtn = document.querySelector("#okBtn");
const flyCard = document.querySelector("#flyCard");

let selectedFile = null;
let selectedImageUrl = "";
let latestPrediction = null;

// Show only one right-side state at a time.
function showState(stateName) {
    idleState.classList.toggle("hidden", stateName !== "idle");
    loadingState.classList.toggle("hidden", stateName !== "loading");
    resultState.classList.toggle("hidden", stateName !== "result");
}

function showError(message) {
    errorMessage.textContent = message;
}

function clearError() {
    errorMessage.textContent = "";
}

function isImageFile(file) {
    return file && file.type.startsWith("image/");
}

// Load a local preview before sending the image to Flask.
function handleFile(file) {
    clearError();

    if (!isImageFile(file)) {
        resetUploadOnly();
        showError("Please choose a valid image file.");
        return;
    }

    selectedFile = file;

    if (selectedImageUrl) {
        URL.revokeObjectURL(selectedImageUrl);
    }

    selectedImageUrl = URL.createObjectURL(file);
    previewImage.src = selectedImageUrl;
    previewWrap.classList.remove("is-empty");
    dropTitle.textContent = file.name;
    classifyBtn.disabled = false;
    showState("idle");
    clearBins();
}

function resetUploadOnly() {
    selectedFile = null;
    fileInput.value = "";
    classifyBtn.disabled = true;
    dropTitle.textContent = "Drop image here";
    previewImage.removeAttribute("src");
    previewWrap.classList.add("is-empty");

    if (selectedImageUrl) {
        URL.revokeObjectURL(selectedImageUrl);
        selectedImageUrl = "";
    }
}

function clearBins() {
    document.querySelectorAll(".bin").forEach((bin) => {
        bin.classList.remove("is-active");
    });
}

function highlightBin(label) {
    clearBins();
    const bin = document.querySelector(`[data-bin="${label}"]`);

    if (bin) {
        bin.classList.add("is-active");
    }
}

// Display the prediction returned by POST /predict.
function renderResult(data) {
    const label = data.prediction;
    const info = wasteInfo[label] || {
        name: data.display_name || label,
        icon: "♻",
        message: "The model found the closest waste category.",
    };
    const confidence = Number(data.confidence || 0);
    const confidencePercent = data.confidence_percent || Math.round(confidence * 100);

    latestPrediction = label;
    resultBadge.textContent = info.icon;
    predictionName.textContent = info.name;
    friendlyMessage.textContent = info.message;
    confidenceText.textContent = `${confidencePercent}%`;
    confidenceBar.style.width = `${confidencePercent}%`;

    showState("result");
    highlightBin(label);
}

async function classifyWaste() {
    if (!selectedFile) {
        showError("Please choose an image first.");
        return;
    }

    clearError();
    showState("loading");
    classifyBtn.disabled = true;

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
        const response = await fetch("/predict", {
            method: "POST",
            body: formData,
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Prediction failed. Please try again.");
        }

        renderResult(data);
    } catch (error) {
        showState("idle");
        showError(error.message);
    } finally {
        classifyBtn.disabled = false;
    }
}

// Animate the preview image into the highlighted trash bin.
function animateIntoBin() {
    const targetBin = document.querySelector(`[data-bin="${latestPrediction}"] .bin-body`);

    if (!targetBin || !selectedImageUrl) {
        resetAll();
        return;
    }

    const imageBox = previewImage.getBoundingClientRect();
    const binBox = targetBin.getBoundingClientRect();
    const startX = imageBox.left;
    const startY = imageBox.top;
    const endX = binBox.left + binBox.width / 2 - imageBox.width / 2;
    const endY = binBox.top + binBox.height / 2 - imageBox.height / 2;

    flyCard.style.display = "block";
    flyCard.style.left = `${startX}px`;
    flyCard.style.top = `${startY}px`;
    flyCard.style.width = `${imageBox.width}px`;
    flyCard.style.height = `${imageBox.height}px`;
    flyCard.style.backgroundImage = `url("${selectedImageUrl}")`;
    flyCard.style.transform = "translate(0, 0) scale(1)";
    flyCard.classList.remove("is-moving");

    requestAnimationFrame(() => {
        flyCard.classList.add("is-moving");
        flyCard.style.transform = `translate(${endX - startX}px, ${endY - startY}px) scale(0.14) rotate(12deg)`;
    });

    setTimeout(() => {
        flyCard.style.display = "none";
        flyCard.style.backgroundImage = "";
        resetAll();
    }, 820);
}

function resetAll() {
    latestPrediction = null;
    resetUploadOnly();
    clearBins();
    showState("idle");
    confidenceBar.style.width = "0%";
}

// Click upload.
fileInput.addEventListener("change", () => {
    handleFile(fileInput.files[0]);
});

// Drag and drop upload.
["dragenter", "dragover"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropZone.classList.add("is-dragging");
    });
});

["dragleave", "drop"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropZone.classList.remove("is-dragging");
    });
});

dropZone.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];
    handleFile(file);
});

uploadForm.addEventListener("submit", (event) => {
    event.preventDefault();
    classifyWaste();
});

okBtn.addEventListener("click", animateIntoBin);
