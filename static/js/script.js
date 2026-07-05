const labels = {
    plastic_bottle: "Plastic bottle",
    carton_brick: "Carton brick",
    metal_packaging: "Metal packaging",
    household_waste: "Household waste",
    paper_cardboard: "Paper/cardboard",
    glass: "Glass",
};

const tips = {
    plastic_bottle: "Rinse it out and toss it in your recycling bin. Remove the cap if possible.",
    carton_brick: "These go in recycling. Flatten and rinse before dropping off.",
    metal_packaging: "Metal cans and tins are recyclable. Rinse and crush them to save space.",
    household_waste: "This goes in your general waste bin. Reduce where you can!",
    paper_cardboard: "Break it down flat and keep it dry - great for paper recycling.",
    glass: "Glass is endlessly recyclable! Rinse and bring to a glass bank near you.",
};

const unsupportedTip =
    "Upload a clear image of plastic bottle, carton brick, metal packaging, household waste, paper/cardboard, or glass.";

const state = {
    status: "empty",
    file: null,
    prediction: null,
    previewUrl: "",
};

const sortedItems = {
    plastic_bottle: [],
    carton_brick: [],
    metal_packaging: [],
    household_waste: [],
    paper_cardboard: [],
    glass: [],
};

const uploadForm = document.querySelector("#uploadForm");
const uploadArea = document.querySelector("#uploadArea");
const fileInput = document.querySelector("#fileInput");
const chooseButton = document.querySelector("#chooseButton");
const previewCard = document.querySelector("#previewCard");
const previewImage = document.querySelector("#previewImage");
const fileName = document.querySelector("#fileName");
const fileSize = document.querySelector("#fileSize");
const classifyButton = document.querySelector("#classifyButton");
const removeButton = document.querySelector("#removeButton");
const loadingCard = document.querySelector("#loadingCard");
const errorCard = document.querySelector("#errorCard");
const errorText = document.querySelector("#errorText");
const resultCard = document.querySelector("#resultCard");
const resultName = document.querySelector("#resultName");
const resultImage = document.querySelector("#resultImage");
const confidencePill = document.querySelector("#confidencePill");
const confidenceFill = document.querySelector("#confidenceFill");
const tipText = document.querySelector("#tipText");
const resetButton = document.querySelector("#resetButton");
const binCards = document.querySelectorAll(".bin-card");
const flyingImage = document.querySelector("#flyingImage");
const binModal = document.querySelector("#binModal");
const binModalTitle = document.querySelector("#binModalTitle");
const binGallery = document.querySelector("#binGallery");
const emptyBinMessage = document.querySelector("#emptyBinMessage");
const closeBinModal = document.querySelector("#closeBinModal");

function formatFileSize(bytes) {
    if (bytes < 1024 * 1024) {
        return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function isValidImage(file) {
    return file && file.type.startsWith("image/");
}

function setState(nextState) {
    Object.assign(state, nextState);
    render();
}

function clearPreviewUrl() {
    if (state.previewUrl) {
        URL.revokeObjectURL(state.previewUrl);
        state.previewUrl = "";
    }
}

function resetState() {
    clearPreviewUrl();
    fileInput.value = "";
    setState({
        status: "empty",
        file: null,
        prediction: null,
        previewUrl: "",
    });
}

function selectFile(file) {
    if (!isValidImage(file)) {
        clearPreviewUrl();
        fileInput.value = "";
        setState({
            status: "error",
            file: null,
            prediction: null,
            previewUrl: "",
        });
        errorText.textContent = "Please choose a valid image file.";
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        clearPreviewUrl();
        fileInput.value = "";
        setState({
            status: "error",
            file: null,
            prediction: null,
            previewUrl: "",
        });
        errorText.textContent = "Please choose an image under 10 MB.";
        return;
    }

    clearPreviewUrl();
    const previewUrl = URL.createObjectURL(file);
    setState({
        status: "selected",
        file,
        prediction: null,
        previewUrl,
    });
}

function updateBins(activePrediction) {
    binCards.forEach((card) => {
        card.classList.toggle("active", card.dataset.bin === activePrediction);
    });
}

function animateConfidenceBar(finalPercent) {
    const start = performance.now();
    const duration = 500;

    function frame(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        confidenceFill.style.width = `${finalPercent * eased}%`;

        if (progress < 1) {
            requestAnimationFrame(frame);
        }
    }

    confidenceFill.style.width = "0%";
    requestAnimationFrame(frame);
}

function renderResult(prediction) {
    const predictionKey = prediction.prediction;
    const percent = Number(
        prediction.confidence_percent ?? Math.round(Number(prediction.confidence || 0) * 100)
    );

    resultImage.src = state.previewUrl;
    resultCard.classList.toggle("invalid-result", !prediction.is_valid_waste);

    if (!prediction.is_valid_waste) {
        resultName.textContent = "Unsupported or uncertain image";
        confidencePill.textContent = "Not classified";
        tipText.textContent = prediction.message || unsupportedTip;
        updateBins(null);
        confidenceFill.style.width = "0%";
        resultCard.classList.add("is-visible");
        resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
        return;
    }

    resultName.textContent = prediction.display_name || labels[predictionKey] || "Unknown";
    confidencePill.textContent = `${percent}% confident`;
    tipText.textContent = tips[predictionKey] || "Dispose of this item based on your local waste rules.";
    updateBins(predictionKey);
    resultCard.classList.add("is-visible");
    animateConfidenceBar(percent);
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function storeCurrentItem() {
    if (!state.prediction || !state.previewUrl || !state.prediction.is_valid_waste) {
        return;
    }

    const predictionKey = state.prediction.prediction;
    const percent = Number(
        state.prediction.confidence_percent ?? Math.round(Number(state.prediction.confidence || 0) * 100)
    );

    sortedItems[predictionKey].push({
        imageUrl: state.previewUrl,
        label: state.prediction.display_name || labels[predictionKey] || "Unknown",
        confidence: percent,
    });
}

function resetAfterAnimation() {
    state.previewUrl = "";
    fileInput.value = "";
    setState({
        status: "empty",
        file: null,
        prediction: null,
        previewUrl: "",
    });
}

function animateImageIntoBin() {
    if (!state.prediction || !state.previewUrl) {
        resetState();
        return;
    }

    if (!state.prediction.is_valid_waste) {
        resetState();
        return;
    }

    const predictionKey = state.prediction.prediction;
    const targetBin = document.querySelector(`[data-bin="${predictionKey}"]`);
    const targetBody = targetBin?.querySelector(".bin-body");

    if (!targetBin || !targetBody) {
        storeCurrentItem();
        resetAfterAnimation();
        return;
    }

    const imageBox = resultImage.getBoundingClientRect();
    const binBox = targetBody.getBoundingClientRect();
    const startX = imageBox.left;
    const startY = imageBox.top;
    const endX = binBox.left + binBox.width / 2 - imageBox.width / 2;
    const endY = binBox.top + binBox.height / 2 - imageBox.height / 2;

    storeCurrentItem();
    targetBin.classList.add("receiving");

    flyingImage.style.display = "block";
    flyingImage.style.left = `${startX}px`;
    flyingImage.style.top = `${startY}px`;
    flyingImage.style.width = `${imageBox.width}px`;
    flyingImage.style.height = `${imageBox.height}px`;
    flyingImage.style.backgroundImage = `url("${state.previewUrl}")`;
    flyingImage.style.transform = "translate(0, 0) scale(1) rotate(0deg)";
    flyingImage.classList.remove("is-moving");

    requestAnimationFrame(() => {
        flyingImage.classList.add("is-moving");
        flyingImage.style.transform = `translate(${endX - startX}px, ${endY - startY}px) scale(0.12) rotate(18deg)`;
    });

    setTimeout(() => {
        flyingImage.style.display = "none";
        flyingImage.style.backgroundImage = "";
        targetBin.classList.remove("receiving");
        resetAfterAnimation();
    }, 880);
}

function openBinGallery(binKey) {
    const items = sortedItems[binKey] || [];

    binModalTitle.textContent = labels[binKey] || "Waste bin";
    binGallery.innerHTML = "";
    emptyBinMessage.classList.toggle("is-hidden", items.length > 0);

    items.forEach((item) => {
        const card = document.createElement("article");
        card.className = "gallery-item";

        const image = document.createElement("img");
        image.src = item.imageUrl;
        image.alt = item.label;

        const caption = document.createElement("span");
        caption.textContent = `${item.confidence}% confident`;

        card.append(image, caption);
        binGallery.appendChild(card);
    });

    binModal.classList.remove("is-hidden");
}

function closeGallery() {
    binModal.classList.add("is-hidden");
}

function render() {
    const isEmpty = state.status === "empty";
    const isSelected = state.status === "selected";
    const isLoading = state.status === "loading";
    const isResult = state.status === "result";
    const isError = state.status === "error";

    uploadArea.classList.toggle("is-hidden", isLoading || isResult);
    previewCard.classList.toggle("is-hidden", !isSelected);
    loadingCard.classList.toggle("is-hidden", !isLoading);
    errorCard.classList.toggle("is-hidden", !isError);
    resultCard.classList.toggle("is-hidden", !isResult);

    if (!isResult) {
        resultCard.classList.remove("is-visible");
        confidenceFill.style.width = "0%";
    }

    if (isEmpty || isSelected || isError) {
        updateBins(null);
    }

    if (isSelected && state.file) {
        previewImage.src = state.previewUrl;
        fileName.textContent = state.file.name;
        fileSize.textContent = formatFileSize(state.file.size);
    }

    if (isLoading) {
        classifyButton.disabled = true;
    } else {
        classifyButton.disabled = false;
    }

    if (isResult && state.prediction) {
        renderResult(state.prediction);
    }
}

async function classifyWaste() {
    if (!state.file) {
        errorText.textContent = "Please choose an image first.";
        setState({ status: "error" });
        return;
    }

    setState({ status: "loading", prediction: null });

    const form = new FormData();
    form.append("file", state.file);

    try {
        const response = await fetch("/predict", {
            method: "POST",
            body: form,
        });
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Couldn't process that image. Try a clearer photo.");
        }

        setState({ status: "result", prediction: data });
    } catch (error) {
        errorText.textContent = error.message || "Couldn't process that image. Try a clearer photo.";
        setState({ status: "error", prediction: null });
    }
}

chooseButton.addEventListener("click", () => {
    fileInput.click();
});

uploadArea.addEventListener("click", (event) => {
    if (event.target !== chooseButton) {
        fileInput.click();
    }
});

uploadArea.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        fileInput.click();
    }
});

fileInput.addEventListener("change", () => {
    selectFile(fileInput.files[0]);
});

["dragenter", "dragover"].forEach((eventName) => {
    uploadArea.addEventListener(eventName, (event) => {
        event.preventDefault();
        uploadArea.classList.add("is-dragover");
    });
});

["dragleave", "drop"].forEach((eventName) => {
    uploadArea.addEventListener(eventName, (event) => {
        event.preventDefault();
        uploadArea.classList.remove("is-dragover");
    });
});

uploadArea.addEventListener("drop", (event) => {
    selectFile(event.dataTransfer.files[0]);
});

uploadForm.addEventListener("submit", (event) => {
    event.preventDefault();
    classifyWaste();
});

removeButton.addEventListener("click", resetState);
resetButton.addEventListener("click", animateImageIntoBin);
closeBinModal.addEventListener("click", closeGallery);
binModal.addEventListener("click", (event) => {
    if (event.target === binModal) {
        closeGallery();
    }
});

binCards.forEach((card) => {
    card.addEventListener("click", () => {
        openBinGallery(card.dataset.bin);
    });

    card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            openBinGallery(card.dataset.bin);
        }
    });
});

render();
