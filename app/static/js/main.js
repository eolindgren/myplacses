const state = {
  latitude: null,
  longitude: null,
  selectedProjectId: null,
};

const placeForm = document.getElementById("place-form");
const gpsBtn = document.getElementById("gps-btn");
const locationStatus = document.getElementById("location-status");
const placesList = document.getElementById("places");
const projectSelect = document.getElementById("project_id");
const newProjectNameInput = document.getElementById("new_project_name");
const createProjectBtn = document.getElementById("create-project-btn");

function renderEntry(entry) {
  const mapsUrl = `https://www.google.com/maps?q=${entry.latitude},${entry.longitude}`;
  const projectText = entry.project_name ? `<div class="meta">Projekt: ${entry.project_name}</div>` : "";
  const noteText = entry.note ? `<p>${entry.note}</p>` : "<p>Ingen anteckning.</p>";
  return `
    <strong>${entry.place_name}</strong>
    ${projectText}
    ${noteText}
    <div class="meta">Lat: ${entry.latitude.toFixed(5)}, Lng: ${entry.longitude.toFixed(5)} | ${entry.created_at}</div>
    <p><a href="${mapsUrl}" target="_blank" rel="noopener noreferrer">Öppna i Google Maps</a></p>
  `;
}

async function loadProjects() {
  const response = await fetch("/api/projects");
  if (response.status === 401) {
    window.location.href = "/login";
    return;
  }
  if (!response.ok) {
    locationStatus.textContent = "Kunde inte hämta projektlistan.";
    return;
  }

  const projects = await response.json();
  projectSelect.innerHTML = "<option value=\"\">Välj projekt...</option>";

  projects.forEach((project) => {
    const option = document.createElement("option");
    option.value = String(project.id);
    option.textContent = project.name;
    projectSelect.appendChild(option);
  });

  if (!state.selectedProjectId && projects.length > 0) {
    state.selectedProjectId = Number(projects[0].id);
    projectSelect.value = String(projects[0].id);
  }
}

async function loadData() {
  if (!state.selectedProjectId) {
    placesList.innerHTML = "";
    const li = document.createElement("li");
    li.textContent = "Välj eller skapa ett projekt för att se sparade platser.";
    placesList.appendChild(li);
    return;
  }

  const query = `?project_id=${state.selectedProjectId}`;
  const placesRes = await fetch(`/api/locations${query}`);
  if (placesRes.status === 401) {
    window.location.href = "/login";
    return;
  }
  if (!placesRes.ok) {
    return;
  }
  const places = await placesRes.json();
  placesList.innerHTML = "";

  if (places.length === 0) {
    const li = document.createElement("li");
    li.textContent = "Inga platser sparade för valt projekt än.";
    placesList.appendChild(li);
    return;
  }

  places.forEach((entry) => {
    const li = document.createElement("li");
    li.innerHTML = renderEntry(entry);
    placesList.appendChild(li);
  });
}

async function createProject() {
  const name = String(newProjectNameInput.value || "").trim();
  if (!name) {
    locationStatus.textContent = "Ange ett projektnamn.";
    return;
  }

  const response = await fetch("/api/projects", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ name }),
  });

  if (!response.ok) {
    if (response.status === 401) {
      window.location.href = "/login";
      return;
    }
    locationStatus.textContent = "Kunde inte skapa projekt. Namnet kanske redan finns.";
    return;
  }

  const project = await response.json();
  newProjectNameInput.value = "";
  await loadProjects();
  state.selectedProjectId = Number(project.id);
  projectSelect.value = String(project.id);
  locationStatus.textContent = "Projekt skapat.";
  await loadData();
}

function fetchLocation() {
  if (!window.isSecureContext) {
    locationStatus.textContent = "Mobilens webbläsare blockerar GPS på osäker anslutning (http). Använd https eller fyll i manuell position.";
    return;
  }

  if (!navigator.geolocation) {
    locationStatus.textContent = "Din enhet stödjer inte geolokation.";
    return;
  }

  locationStatus.textContent = "Hämtar position...";
  navigator.geolocation.getCurrentPosition(
    (position) => {
      state.latitude = position.coords.latitude;
      state.longitude = position.coords.longitude;
      locationStatus.textContent = `Position hämtad: ${state.latitude.toFixed(5)}, ${state.longitude.toFixed(5)}`;
    },
    (error) => {
      const errorTextByCode = {
        1: "Platsåtkomst nekades. Tillåt plats i webbläsaren.",
        2: "Platsinformation är inte tillgänglig just nu.",
        3: "Timeout vid hämtning av position. Försök igen.",
      };
      const hint = errorTextByCode[error.code] || "Okänt fel vid hämtning av position.";
      locationStatus.textContent = `${hint} Du kan också fylla i manuell position.`;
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

  const formData = new FormData(placeForm);
  const manualLatitude = String(formData.get("manual_latitude") || "").trim();
  const manualLongitude = String(formData.get("manual_longitude") || "").trim();

  if (manualLatitude && manualLongitude) {
    state.latitude = Number.parseFloat(manualLatitude);
    state.longitude = Number.parseFloat(manualLongitude);
  }

  if (state.latitude === null || state.longitude === null) {
    locationStatus.textContent = "Tryck på 'Hämta min plats' eller fyll i manuell position innan du sparar.";
    return;
  }

  if (Number.isNaN(state.latitude) || Number.isNaN(state.longitude)) {
    locationStatus.textContent = "Manuell position måste vara giltiga siffror.";
    return;
  }

  const payload = {
    project_id: state.selectedProjectId,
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
    if (response.status === 401) {
      window.location.href = "/login";
      return;
    }
    locationStatus.textContent = "Kunde inte spara platsen.";
    return;
  }

  placeForm.reset();
  locationStatus.textContent = "Plats sparad.";
  await loadData();
}

gpsBtn.addEventListener("click", fetchLocation);
placeForm.addEventListener("submit", savePlace);
createProjectBtn.addEventListener("click", createProject);
projectSelect.addEventListener("change", async () => {
  const selected = String(projectSelect.value || "").trim();
  state.selectedProjectId = selected ? Number(selected) : null;
  await loadData();
});

(async () => {
  await loadProjects();
  await loadData();
})();
