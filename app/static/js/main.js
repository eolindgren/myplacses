const state = {
  latitude: null,
  longitude: null,
};

const placeForm = document.getElementById("place-form");
const gpsBtn = document.getElementById("gps-btn");
const locationStatus = document.getElementById("location-status");
const latestBox = document.getElementById("latest");
const historyList = document.getElementById("history");

function renderEntry(entry) {
  const mapsUrl = `https://www.google.com/maps?q=${entry.latitude},${entry.longitude}`;
  const noteText = entry.note ? `<p>${entry.note}</p>` : "<p>Ingen anteckning.</p>";
  return `
    <strong>${entry.place_name}</strong>
    ${noteText}
    <div class="meta">Lat: ${entry.latitude.toFixed(5)}, Lng: ${entry.longitude.toFixed(5)} | ${entry.created_at}</div>
    <p><a href="${mapsUrl}" target="_blank" rel="noopener noreferrer">Oppna i Google Maps</a></p>
  `;
}

async function loadData() {
  const latestRes = await fetch("/api/location");
  if (latestRes.ok) {
    const latest = await latestRes.json();
    if (latest) {
      latestBox.innerHTML = renderEntry(latest);
      latestBox.classList.remove("latest-empty");
    }
  }

  const historyRes = await fetch("/api/locations");
  if (!historyRes.ok) {
    return;
  }
  const history = await historyRes.json();
  historyList.innerHTML = "";

  history.forEach((entry) => {
    const li = document.createElement("li");
    li.innerHTML = renderEntry(entry);
    historyList.appendChild(li);
  });
}

function fetchLocation() {
  if (!navigator.geolocation) {
    locationStatus.textContent = "Din enhet stodjer inte geolokation.";
    return;
  }

  locationStatus.textContent = "Hamtar position...";
  navigator.geolocation.getCurrentPosition(
    (position) => {
      state.latitude = position.coords.latitude;
      state.longitude = position.coords.longitude;
      locationStatus.textContent = `Position hamtad: ${state.latitude.toFixed(5)}, ${state.longitude.toFixed(5)}`;
    },
    (error) => {
      locationStatus.textContent = `Kunde inte hamta position (${error.message}).`;
    },
    {
      enableHighAccuracy: true,
      timeout: 10000,
      maximumAge: 0,
    },
  );
}

async function savePlace(event) {
  event.preventDefault();

  if (state.latitude === null || state.longitude === null) {
    locationStatus.textContent = "Tryck pa 'Hamta min plats' innan du sparar.";
    return;
  }

  const formData = new FormData(placeForm);
  const payload = {
    place_name: String(formData.get("place_name") || "").trim(),
    note: String(formData.get("note") || "").trim(),
    latitude: state.latitude,
    longitude: state.longitude,
  };

  const response = await fetch("/api/location", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    locationStatus.textContent = "Kunde inte spara platsen.";
    return;
  }

  placeForm.reset();
  locationStatus.textContent = "Plats sparad.";
  await loadData();
}

gpsBtn.addEventListener("click", fetchLocation);
placeForm.addEventListener("submit", savePlace);

loadData();
