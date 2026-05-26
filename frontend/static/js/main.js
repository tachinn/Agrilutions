document.addEventListener("DOMContentLoaded", () => {
    console.log("Agrilutions V.26 Core Online.");

    // ==========================================
    // 1. GLOBAL STATE & DASHBOARD CHECK
    // ==========================================
    const checkOnboarding = async () => {
        const lockedView = document.getElementById('onboarding-locked');
        const dashboardContent = document.getElementById('dashboard-content');
        const hasFarmOverview = document.getElementById('dashboard-map')
            || document.getElementById('farm-location-full');
        if (!lockedView && !dashboardContent && !hasFarmOverview) return;

        try {
            const response = await fetch('/api/status');
            const data = await response.json();

            if (lockedView) lockedView.style.display = 'none';
            if (dashboardContent || hasFarmOverview) {
                if (dashboardContent) dashboardContent.style.visibility = 'visible';
                // Populate UI from the current saved farm data.
                const titleEl = document.getElementById('farm-title');
                if (titleEl) titleEl.innerText = (data.location?.city || "MY FARM").toUpperCase();

                const locStat = document.getElementById('farm-loc-stat');
                if (locStat) {
                    const district = data.location?.district || '';
                    const state = data.location?.state || '';
                    locStat.innerText = [district, state].filter(Boolean).join(', ') || '--';
                }

                const sizeEl = document.getElementById('farm-size');
                if (sizeEl) sizeEl.innerText = data.area?.acres ? `${data.area.acres} Acres` : '--';

                const hectaresEl = document.getElementById('farm-hectares');
                if (hectaresEl) hectaresEl.innerText = data.area?.hectares ? `${data.area.hectares} Hectares` : '--';

                const squareMetersEl = document.getElementById('farm-square-meters');
                if (squareMetersEl) squareMetersEl.innerText = data.area?.square_meters ? `${data.area.square_meters} Sq. Meters` : '--';

                const cropsStat = document.getElementById('farm-crops-stat');
                if (cropsStat && data.crops) cropsStat.innerText = data.crops.join(', ') || '--';

                const countryEl = document.getElementById('farm-country');
                if (countryEl) countryEl.innerText = data.location?.country || '--';

                const fullLocationEl = document.getElementById('farm-location-full');
                if (fullLocationEl) {
                    fullLocationEl.innerText = [
                        data.location?.address,
                        data.location?.city,
                        data.location?.taluka,
                        data.location?.district,
                        data.location?.state,
                        data.location?.country
                    ].filter(Boolean).join(', ') || '--';
                }

                const fullCropsEl = document.getElementById('farm-crops-full');
                if (fullCropsEl) fullCropsEl.innerText = data.crops?.join(', ') || '--';

                const fullSizeEl = document.getElementById('farm-size-full');
                if (fullSizeEl) {
                    fullSizeEl.innerText = data.area
                        ? `${data.area.acres || '--'} acres | ${data.area.hectares || '--'} hectares | ${data.area.square_meters || '--'} m2`
                        : '--';
                }

                const fullOthersEl = document.getElementById('farm-others-full');
                if (fullOthersEl) {
                    const problems = data.others?.problems?.join(', ');
                    fullOthersEl.innerText = [problems, data.others?.notes].filter(Boolean).join(' | ') || '--';
                }

                const summaryLocationEl = document.getElementById('farm-summary-location');
                if (summaryLocationEl) {
                    summaryLocationEl.innerText = [
                        data.location?.address,
                        data.location?.city,
                        data.location?.taluka,
                        data.location?.district,
                        data.location?.state
                    ].filter(Boolean).join(', ') || '--';
                    summaryLocationEl.title = summaryLocationEl.innerText;
                }

                const summaryCropsEl = document.getElementById('farm-summary-crops');
                if (summaryCropsEl) {
                    summaryCropsEl.innerText = data.crops?.join(', ') || '--';
                    summaryCropsEl.title = summaryCropsEl.innerText;
                }

                const summaryMachinesEl = document.getElementById('farm-summary-machines');
                if (summaryMachinesEl) {
                    summaryMachinesEl.innerText = data.resources?.machines?.join(', ') || '--';
                    summaryMachinesEl.title = summaryMachinesEl.innerText;
                }

                const summarySizeEl = document.getElementById('farm-summary-size');
                if (summarySizeEl) {
                    summarySizeEl.innerText = data.area?.acres ? `${data.area.acres} acres` : '--';
                    summarySizeEl.title = summarySizeEl.innerText;
                }

                const summaryFertilizersEl = document.getElementById('farm-summary-fertilizers');
                if (summaryFertilizersEl) {
                    summaryFertilizersEl.innerText = data.resources?.fertilizers?.join(', ') || '--';
                    summaryFertilizersEl.title = summaryFertilizersEl.innerText;
                }

                const summaryProblemsEl = document.getElementById('farm-summary-problems');
                if (summaryProblemsEl) {
                    summaryProblemsEl.innerText = data.others?.problems?.join(', ') || '--';
                    summaryProblemsEl.title = summaryProblemsEl.innerText;
                }

                document.querySelectorAll('[data-ai-thought]').forEach(thoughtEl => {
                    const mapType = thoughtEl.dataset.aiThought;
                    const savedThought = data.ai_thoughts?.[mapType]?.text;
                    if (savedThought) thoughtEl.innerText = savedThought;
                });

                populateFarmProfile(data);
                initDashboardMap(data);
            }
        } catch (e) { console.error("Status check failed:", e); }
    };

    // ==========================================
    // 2. ONBOARDING FLOW & MAP LOGIC
    // ==========================================
    let farmPoints = [];
    let pointMarkers = [];
    let polygon = null;
    let map;
    let selectedCrops = [];

    window.addCrop = () => {
        const input = document.getElementById('crop-input');
        if (!input) return;
        const crop = input.value.trim();
        if (crop && !selectedCrops.includes(crop)) {
            selectedCrops.push(crop);
            updateCropsUI();
            input.value = '';
        }
    };

    window.removeCrop = (crop) => {
        selectedCrops = selectedCrops.filter(c => c !== crop);
        updateCropsUI();
    };

    const updateCropsUI = () => {
        const container = document.getElementById('crops-container');
        if (!container) return;
        if (container.querySelector('.crop-row')) return;
        container.innerHTML = selectedCrops.map(crop => `
            <div style="background-color: var(--accent-green); color: white; padding: 5px 12px; border-radius: 20px; font-size: 0.8rem; display: flex; align-items: center; gap: 8px;">
                ${crop}
                <i class="fa-solid fa-xmark" style="cursor: pointer;" onclick="removeCrop('${crop}')"></i>
            </div>
        `).join('');
    };

    // Initialize Map only on onboarding page
    const mapEl = document.getElementById('map');
    if (mapEl) {
        map = L.map('map').setView([20.5937, 78.9629], 5);
        L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
            maxNativeZoom: 19
        }).addTo(map);

        map.on("click", (e) => {
            if (farmPoints.length >= 100) return;
            const marker = L.circleMarker(e.latlng, { radius: 5, color: "#00e676", fillColor: "#00e676", fillOpacity: 1 }).addTo(map);
            farmPoints.push([e.latlng.lat, e.latlng.lng]);
            pointMarkers.push(marker);
        });
    }

    // Exposed to Window for HTML button access
    window.goToStep2 = () => {

        document.getElementById('step1').style.display = 'none';

        document.getElementById('step2').style.display = 'block';

        document.getElementById('step2-dot').classList.add('active');

        document.querySelector('#step2-dot div').style.borderColor =
            'var(--accent-green)';

        setTimeout(() => {
            map.invalidateSize();
        }, 200);
    };

    window.goToStep1 = () => {

        document.getElementById('step2').style.display = 'none';

        document.getElementById('step1').style.display = 'block';

        document.getElementById('step2-dot').classList.remove('active');

        document.querySelector('#step2-dot div').style.borderColor =
            'var(--border-color)';
    };

    window.openOnboardingModal = () => {

        const modal = document.getElementById('onboarding-modal');

        if (!modal) return;

        modal.style.display = 'block';

        setTimeout(() => {
            if (map) map.invalidateSize();
        }, 200);
    };

    window.generateBoundary = () => {
        if (farmPoints.length < 3) return alert("Select at least 3 points on the map.");
        if (polygon) map.removeLayer(polygon);
        polygon = L.polygon(farmPoints, { color: "#00e676", fillColor: "#00ff00", fillOpacity: 0.2 }).addTo(map);
        map.fitBounds(polygon.getBounds());
    };

    window.undoPoint = () => {
        if (farmPoints.length === 0) return;
        farmPoints.pop();
        map.removeLayer(pointMarkers.pop());
        if (polygon) { map.removeLayer(polygon); polygon = null; }
    };

    window.resetFarm = () => {
        farmPoints = [];
        pointMarkers.forEach(m => map.removeLayer(m));
        pointMarkers = [];
        if (polygon) { map.removeLayer(polygon); polygon = null; }
        selectedCrops = [];
        if (typeof updateCropsUI === 'function') updateCropsUI();
    };

    const selectLocationSuggestion = (place) => {
        const searchInput = document.getElementById('map-search');
        const suggestions = document.getElementById('location-suggestions');
        const props = place.properties || {};
        const fullName = [
            props.name,
            props.city,
            props.state,
            props.country
        ]
            .filter(Boolean)
            .join(", ");
        if (searchInput) searchInput.value = fullName;
        if (suggestions) {
            suggestions.innerHTML = '';
            suggestions.style.display = 'none';
        }
        const lon = place.geometry.coordinates[0];
        const lat = place.geometry.coordinates[1];
        map.flyTo([lat, lon], 17, { duration: 1.5 });
    };

    const fetchLocationSuggestions = async (query) => {
        if (!query || query.trim().length < 2) return [];
        const res = await fetch(`https://photon.komoot.io/api/?limit=6&q=${encodeURIComponent(query.trim())}`);
        if (!res.ok) return [];
        const data = await res.json();
        return data.features || [];
    };

    const renderLocationSuggestions = (places) => {
        const suggestions = document.getElementById('location-suggestions');
        if (!suggestions) return;
        suggestions.innerHTML = '';
        if (!places.length) {
            suggestions.style.display = 'none';
            return;
        }
        places.forEach(place => {
            const props = place.properties || {};
            const fullName = [
                props.name,
                props.city,
                props.state,
                props.country
            ]
                .filter(Boolean)
                .join(", ");
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'location-suggestion';
            button.textContent = fullName;
            button.onclick = () => selectLocationSuggestion(place);
            suggestions.appendChild(button);
        });
        suggestions.style.display = 'block';
    };

    let searchDebounce = null;

    const setupLocationSearch = () => {
        const searchInput = document.getElementById('map-search');
        const suggestions = document.getElementById('location-suggestions');
        if (!searchInput || !suggestions) return;

        searchInput.addEventListener('input', () => {
            clearTimeout(searchDebounce);
            searchDebounce = setTimeout(async () => {
                try {
                    renderLocationSuggestions(await fetchLocationSuggestions(searchInput.value));
                } catch (e) {
                    console.error('Location suggestions failed:', e);
                    renderLocationSuggestions([]);
                }
            }, 200);
        });

        searchInput.addEventListener('keydown', async (event) => {
            if (event.key !== 'Enter') return;
            event.preventDefault();
            const places = await fetchLocationSuggestions(searchInput.value);
            if (places.length) selectLocationSuggestion(places[0]);
        });

        document.addEventListener('click', (event) => {
            if (!suggestions.contains(event.target) && event.target !== searchInput) {
                suggestions.style.display = 'none';
            }
        });
    };

    setupLocationSearch();

    window.searchLocation = async () => {
        const query = document.getElementById('map-search')?.value || '';
        const data = await fetchLocationSuggestions(query);
        if (data.length > 0) selectLocationSuggestion(data[0]);
        else alert("Location not found");
    };

    window.finalizeOnboarding = async () => {

        if (!polygon)
            return alert("Generate the farm boundary first.");

        const geojson = polygon.toGeoJSON();

        const areaSqM = turf.area(geojson);

        const center = polygon.getBounds().getCenter();

        const cropRows = [...document.querySelectorAll('.crop-row')]
            .map(row => ({
                name: row.querySelector('.crop-name')?.value.trim() || '',
                size_acres: row.querySelector('.crop-size')?.value || '',
                planting_time: row.querySelector('.crop-time')?.value || '',
                status: row.querySelector('.crop-status')?.value || ''
            }))
            .filter(crop => crop.name);

        const tagValues = (containerId) =>
            [...document.querySelectorAll(`#${containerId} .pill-tag`)]
                .map(tag => tag.dataset.value || tag.textContent.trim())
                .filter(Boolean);

        const cropsForDashboard = cropRows.length
            ? cropRows.map(crop => crop.name)
            : selectedCrops;

        const problems = tagValues('prob-container');
        const machines = tagValues('mach-container');
        const fertilizers = tagValues('fert-container');
        const notes = document.getElementById('notes-input')?.value.trim() || '';

        const finalData = {

            location: {
                country: "India",

                state: document.getElementById('farm-state').value,

                district: document.getElementById('farm-district').value,

                taluka: document.getElementById('farm-taluka')?.value || '',

                city: document.getElementById('farm-city').value,

                address: document.getElementById('farm-address').value,

                center: {
                    lat: center.lat,
                    lng: center.lng
                }
            },

            area: {
                square_meters: Number(areaSqM.toFixed(2)),

                hectares: Number((areaSqM / 10000).toFixed(2)),

                acres: Number((areaSqM * 0.000247105).toFixed(2))
            },

            geojson: geojson,

            crops: cropsForDashboard,

            crop_details: cropRows,

            resources: {
                machines: machines,
                fertilizers: fertilizers
            },

            others: {
                problems: problems,
                notes: notes
            }
        };

        const response = await fetch('/api/complete-onboarding', {

            method: 'POST',

            headers: {
                'Content-Type': 'application/json'
            },

            body: JSON.stringify(finalData)
        });

        const result = await response.json();

        if (result.success) {

            const modal = document.getElementById('onboarding-modal');
            if (modal) modal.style.display = 'none';

            checkOnboarding();

            resetFarm();

            const step2 = document.getElementById('step2');
            if (step2) step2.style.display = 'none';

            const step1 = document.getElementById('step1');
            if (step1) step1.style.display = 'block';

            const step2Dot = document.getElementById('step2-dot');
            if (step2Dot) step2Dot.classList.remove('active');

            if (!modal) window.location.href = '/farm';
        }
    };

    // ==========================================
    // 3. UI EXTRAS (Logout, Parallax, Charts)
    // ==========================================
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.onclick = async () => {
            if (confirm("Logout and reset farm status?")) {
                await fetch('/api/logout', { method: 'POST' });
                window.location.href = '/';
            }
        };
    }

    // ==========================================
    // 4. DASHBOARD MAP & MONITOR TABS
    // ==========================================
    let dashMap = null;
    let currentFarmData = null;

    const csvLines = (value) => (value || []).join('\n');
    const parseLines = (value) => value
        .split('\n')
        .map(item => item.trim())
        .filter(Boolean);

    const buildCropRow = (crop = {}, editable = false) => {
        const row = document.createElement('div');
        row.className = 'profile-crop-row';
        row.innerHTML = `
            <label>Crop Name
                <input class="crop-edit-input crop-profile-name" type="text" value="${crop.name || ''}" ${editable ? '' : 'disabled'}>
            </label>
            <label>Land Size (Acres)
                <input class="crop-edit-input crop-profile-size" type="number" value="${crop.size_acres || ''}" ${editable ? '' : 'disabled'}>
            </label>
            <label>Planting Time
                <input class="crop-edit-input crop-profile-time" type="month" value="${crop.planting_time || ''}" ${editable ? '' : 'disabled'}>
            </label>
            <label>Status
                <select class="crop-edit-select crop-profile-status" ${editable ? '' : 'disabled'}>
                    <option value="Healthy">Healthy</option>
                    <option value="Diseased">Diseased</option>
                    <option value="Harvesting Soon">Harvesting Soon</option>
                </select>
            </label>
            <button class="btn-outline crop-remove-btn edit-only-control" type="button" ${editable ? '' : 'style="display:none;"'}>Remove</button>
        `;
        row.querySelector('.crop-profile-status').value = crop.status || 'Healthy';
        row.querySelector('.crop-remove-btn').onclick = () => row.remove();
        return row;
    };

    const renderProfileCrops = (crops = [], editable = false) => {
        const container = document.getElementById('profile-crops');
        if (!container) return;
        container.innerHTML = '';
        const rows = crops.length ? crops : [{}];
        rows.forEach(crop => container.appendChild(buildCropRow(crop, editable)));
    };

    const setProfileEditMode = (editable) => {
        document.querySelectorAll('.profile-input, .profile-textarea').forEach(input => {
            input.disabled = !editable;
        });
        document.querySelectorAll('.crop-edit-input, .crop-edit-select').forEach(input => {
            input.disabled = !editable;
        });
        document.querySelectorAll('.edit-only-control').forEach(control => {
            control.style.display = editable ? '' : 'none';
        });
        const editBtn = document.getElementById('edit-profile-btn');
        const saveBtn = document.getElementById('save-profile-btn');
        const cancelBtn = document.getElementById('cancel-profile-btn');
        if (editBtn) editBtn.style.display = editable ? 'none' : '';
        if (saveBtn) saveBtn.style.display = editable ? '' : 'none';
        if (cancelBtn) cancelBtn.style.display = editable ? '' : 'none';
    };

    const populateFarmProfile = (data) => {
        currentFarmData = data;
        const values = {
            'profile-state': data.location?.state || '',
            'profile-district': data.location?.district || '',
            'profile-taluka': data.location?.taluka || '',
            'profile-city': data.location?.city || '',
            'profile-address': data.location?.address || '',
            'profile-machines': csvLines(data.resources?.machines),
            'profile-fertilizers': csvLines(data.resources?.fertilizers),
            'profile-problems': csvLines(data.others?.problems),
            'profile-notes': data.others?.notes || ''
        };
        Object.entries(values).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) element.value = value;
        });
        renderProfileCrops(data.crop_details || [], false);
        setProfileEditMode(false);
    };

    const collectFarmProfile = () => ({
        location: {
            state: document.getElementById('profile-state')?.value.trim() || '',
            district: document.getElementById('profile-district')?.value.trim() || '',
            taluka: document.getElementById('profile-taluka')?.value.trim() || '',
            city: document.getElementById('profile-city')?.value.trim() || '',
            address: document.getElementById('profile-address')?.value.trim() || ''
        },
        crop_details: [...document.querySelectorAll('.profile-crop-row')]
            .map(row => ({
                name: row.querySelector('.crop-profile-name')?.value.trim() || '',
                size_acres: row.querySelector('.crop-profile-size')?.value || '',
                planting_time: row.querySelector('.crop-profile-time')?.value || '',
                status: row.querySelector('.crop-profile-status')?.value || 'Healthy'
            }))
            .filter(crop => crop.name),
        resources: {
            machines: parseLines(document.getElementById('profile-machines')?.value || ''),
            fertilizers: parseLines(document.getElementById('profile-fertilizers')?.value || '')
        },
        others: {
            problems: parseLines(document.getElementById('profile-problems')?.value || ''),
            notes: document.getElementById('profile-notes')?.value.trim() || ''
        }
    });

    const setupFarmProfileActions = () => {
        const editBtn = document.getElementById('edit-profile-btn');
        const saveBtn = document.getElementById('save-profile-btn');
        const cancelBtn = document.getElementById('cancel-profile-btn');
        const addCropBtn = document.getElementById('add-profile-crop-btn');

        if (editBtn) editBtn.onclick = () => {
            renderProfileCrops(currentFarmData?.crop_details || [], true);
            setProfileEditMode(true);
        };
        if (cancelBtn) cancelBtn.onclick = () => {
            if (currentFarmData) populateFarmProfile(currentFarmData);
        };
        if (addCropBtn) addCropBtn.onclick = () => {
            document.getElementById('profile-crops')?.appendChild(buildCropRow({}, true));
        };
        if (saveBtn) saveBtn.onclick = async () => {
            const response = await fetch('/api/farm-profile', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(collectFarmProfile())
            });
            const result = await response.json();
            if (!result.success) return alert('Could not save farm profile.');
            populateFarmProfile(result.data);
            const cropsStat = document.getElementById('farm-crops-stat');
            if (cropsStat) cropsStat.innerText = result.data.crops.join(', ') || '--';
            const locStat = document.getElementById('farm-loc-stat');
            if (locStat) locStat.innerText = [result.data.location?.district, result.data.location?.state].filter(Boolean).join(', ') || '--';
            const titleEl = document.getElementById('farm-title');
            if (titleEl) titleEl.innerText = (result.data.location?.city || "MY FARM").toUpperCase();
        };
    };

    const initDashboardMap = (data) => {
        const mapEl = document.getElementById('dashboard-map');
        if (!mapEl || dashMap) return;

        const savedCenter = data.location?.center || {};
        const center = Number.isFinite(savedCenter.lat) && Number.isFinite(savedCenter.lng)
            ? savedCenter
            : { lat: 20.5937, lng: 78.9629 };
        const farmCenter = [center.lat, center.lng];
        const farmZoom = 16;

        dashMap = L.map('dashboard-map', {
            zoomControl: true,
            dragging: true,
            scrollWheelZoom: true,
            doubleClickZoom: true,
            boxZoom: true,
            keyboard: true,
            touchZoom: true
        }).setView(farmCenter, farmZoom);

        L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
            maxNativeZoom: 19
        }).addTo(dashMap);

        if (data.geojson) {
            L.geoJSON(data.geojson, {
                style: { color: '#00e676', weight: 3, fillOpacity: 0 }
            }).addTo(dashMap);
        }

        const recenterBtn = document.getElementById('farm-map-recenter');
        if (recenterBtn) {
            recenterBtn.addEventListener('click', () => {
                dashMap.setView(farmCenter, farmZoom, { animate: true });
            });
        }
    };

    const setupMapRefreshActions = () => {
        const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

        document.querySelectorAll('[data-map-refresh]').forEach(refreshBtn => {
            refreshBtn.addEventListener('click', async () => {
                const mapType = refreshBtn.dataset.mapRefresh;
                const imageColumn = document.querySelector(`[data-map-column="${mapType}"]`);
                const mapImage = document.querySelector(`[data-map-image="${mapType}"]`);
                const thoughtEl = document.querySelector(`[data-ai-thought="${mapType}"]`);
                const thoughtPanel = thoughtEl?.closest('.farm-ai-panel');
                if (!mapType || !imageColumn || !mapImage) return;

                refreshBtn.disabled = true;
                imageColumn.classList.add('is-loading');
                if (thoughtPanel) thoughtPanel.classList.add('is-loading');

                try {
                    const response = await fetch(`/api/refresh-map/${mapType}`, { method: 'POST' });
                    const result = await response.json();

                    if (!response.ok || !result.success) {
                        throw new Error(result.error || 'Could not refresh map.');
                    }

                    await wait(1000);
                    mapImage.src = `${result.image_url || `/analysis-image/${mapType}`}?t=${Date.now()}`;
                    if (thoughtEl && result.ai_thought) thoughtEl.innerText = result.ai_thought;
                    if (result.warning) console.warn(result.warning);
                } catch (error) {
                    alert(error.message || 'Could not refresh this map. Check the server console for details.');
                } finally {
                    imageColumn.classList.remove('is-loading');
                    if (thoughtPanel) thoughtPanel.classList.remove('is-loading');
                    refreshBtn.disabled = false;
                }
            });
        });
    };

    const setupFertilizerPredictor = () => {
        const modal = document.getElementById('fertilizer-model-modal');
        const runBtn = document.getElementById('fertilizer-model-run');
        const form = document.getElementById('fertilizer-predict-form');
        const inputGrid = document.getElementById('fertilizer-input-grid');
        const inputStep = document.getElementById('fertilizer-input-step');
        const loading = document.getElementById('fertilizer-loading');
        const outputStep = document.getElementById('fertilizer-output-step');
        const outputGrid = document.getElementById('fertilizer-output-grid');
        const backBtn = document.getElementById('fertilizer-back-btn');
        if (!modal || !runBtn || !form || !inputGrid || !inputStep || !loading || !outputStep || !outputGrid) return;

        const fields = [
            { key: 'N', label: 'N', unit: 'kg/ha' },
            { key: 'P', label: 'P', unit: 'kg/ha' },
            { key: 'K', label: 'K', unit: 'kg/ha' },
            { key: 'OC', label: 'OC', unit: '%' },
            { key: 'Zinc', label: 'Zinc', unit: 'PPM' },
            { key: 'Magnesium', label: 'Magnesium', unit: 'PPM' },
            { key: 'Ferrous', label: 'Ferrous', unit: 'PPM' },
            { key: 'Manganese', label: 'Manganese', unit: 'PPM' },
            { key: 'Boron', label: 'Boron', unit: 'PPM' },
            { key: 'Calcium', label: 'Calcium', unit: 'PPM' },
            { key: 'Sulphur', label: 'Sulphur', unit: 'PPM' },
            { key: 'Copper', label: 'Copper', unit: 'PPM' },
            { key: 'pH', label: 'pH', unit: '' },
            { key: 'EC', label: 'EC', unit: 'dS/m2' },
            { key: 'Sodium', label: 'Sodium', unit: 'Mg/ha' },
            { key: 'Free Lime', label: 'Free Lime', unit: '%' }
        ];

        const openModal = () => {
            modal.classList.add('is-open');
            modal.setAttribute('aria-hidden', 'false');
            inputStep.style.display = '';
            loading.classList.remove('is-visible');
            outputStep.classList.remove('is-visible');
        };

        const closeModal = () => {
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        };

        if (!inputGrid.children.length) {
            inputGrid.innerHTML = fields.map(field => `
                <div class="fertilizer-field">
                    <label for="fert-${field.key.replace(/\s+/g, '-').toLowerCase()}">
                        <span>${field.label}</span>
                        <span>${field.unit}</span>
                    </label>
                    <input id="fert-${field.key.replace(/\s+/g, '-').toLowerCase()}" name="${field.key}" type="number" step="any" required>
                </div>
            `).join('');
        }

        runBtn.addEventListener('click', openModal);
        modal.querySelectorAll('[data-fertilizer-close]').forEach(closeEl => {
            closeEl.addEventListener('click', closeModal);
        });

        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && modal.classList.contains('is-open')) closeModal();
        });

        if (backBtn) {
            backBtn.addEventListener('click', () => {
                inputStep.style.display = '';
                outputStep.classList.remove('is-visible');
                outputGrid.innerHTML = '';
            });
        }

        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const payload = {};
            fields.forEach(field => {
                payload[field.key] = form.elements[field.key]?.value;
            });

            inputStep.style.display = 'none';
            outputStep.classList.remove('is-visible');
            outputGrid.innerHTML = '';
            loading.classList.add('is-visible');

            const startedAt = Date.now();
            try {
                const response = await fetch('/api/predict-fertilizer-quantity', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const result = await response.json();
                const elapsed = Date.now() - startedAt;
                if (elapsed < 1000) {
                    await new Promise(resolve => setTimeout(resolve, 1000 - elapsed));
                }
                if (!response.ok || !result.success) {
                    throw new Error(result.error || 'Prediction failed.');
                }

                outputGrid.innerHTML = (result.outputs || []).map(item => `
                    <div class="fertilizer-output-card">
                        <strong>${item.name}</strong>
                        <span>${item.value} ${item.unit}</span>
                    </div>
                `).join('');
                loading.classList.remove('is-visible');
                outputStep.classList.add('is-visible');
            } catch (error) {
                loading.classList.remove('is-visible');
                inputStep.style.display = '';
                alert(error.message || 'Could not run this model.');
            }
        });
    };

    const setupYieldPredictor = () => {
        const modal = document.getElementById('yield-model-modal');
        const runBtn = document.getElementById('yield-model-run');
        const form = document.getElementById('yield-predict-form');
        const inputStep = document.getElementById('yield-input-step');
        const loading = document.getElementById('yield-loading');
        const outputStep = document.getElementById('yield-output-step');
        const outputGrid = document.getElementById('yield-output-grid');
        const backBtn = document.getElementById('yield-back-btn');
        const itemSelect = document.getElementById('yield-item');
        if (!modal || !runBtn || !form || !inputStep || !loading || !outputStep || !outputGrid || !itemSelect) return;

        const fallbackItems = ['Cassava', 'Maize', 'Plantains', 'Potatoes', 'Rice', 'Sorghum', 'Soybeans', 'Sweet Potatoes', 'Wheat', 'Yams'];
        const populateItems = async () => {
            if (itemSelect.children.length) return;
            let items = fallbackItems;
            try {
                const response = await fetch('/api/yield-options');
                const result = await response.json();
                if (result.success && result.items?.length) items = result.items;
            } catch (error) {
                console.warn('Could not load yield options:', error);
            }
            itemSelect.innerHTML = items.map(item => `<option value="${item}">${item}</option>`).join('');
        };

        const openModal = async () => {
            await populateItems();
            modal.classList.add('is-open');
            modal.setAttribute('aria-hidden', 'false');
            inputStep.style.display = '';
            loading.classList.remove('is-visible');
            outputStep.classList.remove('is-visible');
        };

        const closeModal = () => {
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        };

        runBtn.addEventListener('click', openModal);
        modal.querySelectorAll('[data-yield-close]').forEach(closeEl => {
            closeEl.addEventListener('click', closeModal);
        });

        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && modal.classList.contains('is-open')) closeModal();
        });

        if (backBtn) {
            backBtn.addEventListener('click', () => {
                inputStep.style.display = '';
                outputStep.classList.remove('is-visible');
                outputGrid.innerHTML = '';
            });
        }

        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const payload = {
                Item: form.elements.Item?.value,
                Year: form.elements.Year?.value,
                average_rain_fall_mm_per_year: form.elements.average_rain_fall_mm_per_year?.value,
                pesticides_tonnes: form.elements.pesticides_tonnes?.value,
                avg_temp: form.elements.avg_temp?.value
            };

            inputStep.style.display = 'none';
            outputStep.classList.remove('is-visible');
            outputGrid.innerHTML = '';
            loading.classList.add('is-visible');

            const startedAt = Date.now();
            try {
                const response = await fetch('/api/predict-yield', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const result = await response.json();
                const elapsed = Date.now() - startedAt;
                if (elapsed < 1000) {
                    await new Promise(resolve => setTimeout(resolve, 1000 - elapsed));
                }
                if (!response.ok || !result.success) {
                    throw new Error(result.error || 'Prediction failed.');
                }

                outputGrid.innerHTML = (result.outputs || []).map(item => `
                    <div class="fertilizer-output-card">
                        <strong>${item.name}</strong>
                        <span>${item.value} ${item.unit}</span>
                    </div>
                `).join('');
                loading.classList.remove('is-visible');
                outputStep.classList.add('is-visible');
            } catch (error) {
                loading.classList.remove('is-visible');
                inputStep.style.display = '';
                alert(error.message || 'Could not run this model.');
            }
        });
    };

    const setupDiseasePredictor = () => {
        const modal = document.getElementById('disease-model-modal');
        const runBtn = document.getElementById('disease-model-run');
        const form = document.getElementById('disease-predict-form');
        const inputStep = document.getElementById('disease-input-step');
        const loading = document.getElementById('disease-loading');
        const outputStep = document.getElementById('disease-output-step');
        const outputGrid = document.getElementById('disease-output-grid');
        const backBtn = document.getElementById('disease-back-btn');
        const changeImageBtn = document.getElementById('disease-change-image-btn');
        const fileInput = document.getElementById('disease-image-input');
        const fileName = document.getElementById('disease-file-name');
        const uploadHint = document.getElementById('disease-upload-hint');
        if (!modal || !runBtn || !form || !inputStep || !loading || !outputStep || !outputGrid || !fileInput) return;

        const resetDiseaseImage = () => {
            fileInput.value = '';
            if (fileName) fileName.textContent = 'Choose leaf image';
            if (uploadHint) uploadHint.textContent = 'PNG, JPG, JPEG, or WEBP';
        };

        const openModal = () => {
            modal.classList.add('is-open');
            modal.setAttribute('aria-hidden', 'false');
            inputStep.style.display = '';
            loading.classList.remove('is-visible');
            outputStep.classList.remove('is-visible');
        };

        const closeModal = () => {
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        };

        runBtn.addEventListener('click', openModal);
        modal.querySelectorAll('[data-disease-close]').forEach(closeEl => {
            closeEl.addEventListener('click', closeModal);
        });

        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && modal.classList.contains('is-open')) closeModal();
        });

        fileInput.addEventListener('change', () => {
            if (fileName) fileName.textContent = fileInput.files?.[0]?.name || 'Choose leaf image';
            if (uploadHint) {
                uploadHint.textContent = fileInput.files?.length
                    ? 'Click the upload box or Change Image to replace it'
                    : 'PNG, JPG, JPEG, or WEBP';
            }
        });

        if (changeImageBtn) {
            changeImageBtn.addEventListener('click', () => {
                fileInput.click();
            });
        }

        if (backBtn) {
            backBtn.addEventListener('click', () => {
                inputStep.style.display = '';
                outputStep.classList.remove('is-visible');
                outputGrid.innerHTML = '';
                resetDiseaseImage();
                setTimeout(() => fileInput.click(), 0);
            });
        }

        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            if (!fileInput.files?.length) return alert('Please choose a leaf image.');

            inputStep.style.display = 'none';
            outputStep.classList.remove('is-visible');
            outputGrid.innerHTML = '';
            loading.classList.add('is-visible');

            const formData = new FormData();
            formData.append('image', fileInput.files[0]);
            const startedAt = Date.now();

            try {
                const response = await fetch('/api/predict-disease', {
                    method: 'POST',
                    body: formData
                });
                const responseText = await response.text();
                let result = {};
                try {
                    result = responseText ? JSON.parse(responseText) : {};
                } catch (parseError) {
                    throw new Error(responseText || `Server returned ${response.status}.`);
                }
                const elapsed = Date.now() - startedAt;
                if (elapsed < 1000) {
                    await new Promise(resolve => setTimeout(resolve, 1000 - elapsed));
                }
                if (!response.ok || !result.success) {
                    throw new Error(result.error || 'Prediction failed.');
                }

                outputGrid.innerHTML = (result.outputs || []).map(item => `
                    <div class="fertilizer-output-card">
                        <strong>${item.name}</strong>
                        <span title="${item.value} ${item.unit}">${item.value} ${item.unit}</span>
                    </div>
                `).join('');
                loading.classList.remove('is-visible');
                outputStep.classList.add('is-visible');
            } catch (error) {
                loading.classList.remove('is-visible');
                inputStep.style.display = '';
                const message = error.message === 'Failed to fetch'
                    ? 'Could not reach the Flask backend. Make sure the app is running and torch/torchvision are installed in the same Python environment.'
                    : (error.message || 'Could not run this model.');
                alert(message);
            }
        });
    };

    const setupAskAiChat = () => {
        const thread = document.getElementById('assistant-thread');
        const emptyState = document.getElementById('assistant-empty-state');
        const form = document.getElementById('assistant-composer');
        const textarea = document.getElementById('assistant-message-input');
        const imageBtn = document.getElementById('assistant-image-btn');
        const imageInput = document.getElementById('assistant-image-input');
        const preview = document.getElementById('assistant-attachment-preview');
        const sendBtn = document.getElementById('assistant-send-btn');
        const clearBtn = document.getElementById('assistant-clear-chat');
        if (!thread || !form || !textarea || !imageBtn || !imageInput || !preview || !sendBtn) return;

        let attachments = [];

        const hasMessages = () => thread.querySelector('.assistant-message') !== null;

        const updateEmptyState = () => {
            if (emptyState) emptyState.style.display = hasMessages() ? 'none' : '';
            if (clearBtn) clearBtn.disabled = !hasMessages();
        };

        const updateSendState = () => {
            sendBtn.disabled = !textarea.value.trim() && attachments.length === 0;
        };

        const resizeTextarea = () => {
            textarea.style.height = 'auto';
            textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
        };

        const renderPreview = () => {
            preview.innerHTML = '';
            preview.classList.toggle('has-items', attachments.length > 0);

            attachments.forEach((item, index) => {
                const chip = document.createElement('div');
                chip.className = 'assistant-attachment-chip';

                const img = document.createElement('img');
                img.src = item.url;
                img.alt = item.file.name;

                const removeBtn = document.createElement('button');
                removeBtn.type = 'button';
                removeBtn.className = 'assistant-attachment-remove';
                removeBtn.setAttribute('aria-label', 'Remove image');
                removeBtn.innerHTML = '<i class="fa-solid fa-xmark"></i>';
                removeBtn.addEventListener('click', () => {
                    URL.revokeObjectURL(item.url);
                    attachments.splice(index, 1);
                    renderPreview();
                    updateSendState();
                });

                chip.appendChild(img);
                chip.appendChild(removeBtn);
                preview.appendChild(chip);
            });
        };

        const appendUserMessage = (text, images) => {
            const message = document.createElement('article');
            message.className = 'assistant-message user';

            if (images.length) {
                const imageWrap = document.createElement('div');
                imageWrap.className = 'assistant-message-images';
                images.forEach(image => {
                    const img = document.createElement('img');
                    img.src = image.url;
                    img.alt = image.file?.name || image.alt || 'Uploaded image';
                    imageWrap.appendChild(img);
                });
                message.appendChild(imageWrap);
            }

            if (text) {
                const bubble = document.createElement('div');
                bubble.className = 'assistant-message-bubble';
                bubble.textContent = text;
                message.appendChild(bubble);
            }

            thread.appendChild(message);
            updateEmptyState();
            thread.scrollTop = thread.scrollHeight;
        };

        const appendAiMessage = (text, loading = false) => {
            const message = document.createElement('article');
            message.className = loading ? 'assistant-message ai is-loading' : 'assistant-message ai';

            const bubble = document.createElement('div');
            bubble.className = 'assistant-message-bubble';
            bubble.textContent = text;
            message.appendChild(bubble);

            thread.appendChild(message);
            updateEmptyState();
            thread.scrollTop = thread.scrollHeight;
            return message;
        };

        const setAiMessage = (messageEl, text, isError = false) => {
            messageEl.classList.remove('is-loading');
            messageEl.classList.toggle('is-error', isError);
            const bubble = messageEl.querySelector('.assistant-message-bubble');
            if (bubble) bubble.textContent = text;
            thread.scrollTop = thread.scrollHeight;
        };

        const renderSavedHistory = (messages) => {
            thread.querySelectorAll('.assistant-message').forEach(message => message.remove());
            (messages || []).forEach(message => {
                if (message.role === 'user') {
                    appendUserMessage(
                        message.content || '',
                        (message.image_urls || []).map(url => ({ url, alt: 'Saved chat image' }))
                    );
                } else if (message.role === 'assistant') {
                    appendAiMessage(message.content || '');
                }
            });
            updateEmptyState();
            thread.scrollTop = 0;
        };

        const loadSavedHistory = async () => {
            try {
                const response = await fetch('/api/assistant-history');
                const result = await response.json();
                if (response.ok && result.success) {
                    renderSavedHistory(result.messages || []);
                }
            } catch (error) {
                console.warn('Could not load Ask AI history:', error);
                updateEmptyState();
            }
        };

        imageBtn.addEventListener('click', () => imageInput.click());

        if (clearBtn) {
            clearBtn.addEventListener('click', async () => {
                if (!hasMessages()) return;
                try {
                    const response = await fetch('/api/assistant-history', { method: 'DELETE' });
                    const result = await response.json();
                    if (!response.ok || !result.success) {
                        throw new Error(result.error || 'Could not clear chat.');
                    }
                    thread.querySelectorAll('.assistant-message').forEach(message => message.remove());
                    updateEmptyState();
                } catch (error) {
                    alert(error.message || 'Could not clear chat.');
                }
            });
        }

        imageInput.addEventListener('change', () => {
            const selectedFiles = [...imageInput.files].filter(file => file.type.startsWith('image/'));
            selectedFiles.forEach(file => {
                attachments.push({
                    file,
                    url: URL.createObjectURL(file)
                });
            });
            imageInput.value = '';
            renderPreview();
            updateSendState();
        });

        textarea.addEventListener('input', () => {
            resizeTextarea();
            updateSendState();
        });

        textarea.addEventListener('keydown', (event) => {
            if (event.key !== 'Enter' || event.shiftKey) return;
            event.preventDefault();
            form.requestSubmit();
        });

        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const text = textarea.value.trim();
            if (!text && attachments.length === 0) return;

            const sentAttachments = attachments;
            appendUserMessage(text, sentAttachments);
            attachments = [];
            textarea.value = '';
            resizeTextarea();
            renderPreview();
            updateSendState();

            const loadingMessage = appendAiMessage('Thinking with your farm context...', true);
            sendBtn.disabled = true;

            const formData = new FormData();
            formData.append('message', text);
            sentAttachments.forEach(item => {
                formData.append('images', item.file);
            });

            try {
                const response = await fetch('/api/assistant-chat', {
                    method: 'POST',
                    body: formData
                });
                const responseText = await response.text();
                let result = {};
                try {
                    result = responseText ? JSON.parse(responseText) : {};
                } catch (parseError) {
                    const htmlTitle = responseText.match(/<title>(.*?)<\/title>/i)?.[1];
                    throw new Error(htmlTitle || `Server returned ${response.status} instead of JSON. Restart the Flask app if this route was just added.`);
                }
                if (!response.ok || !result.success) {
                    throw new Error(result.error || 'Ask AI failed.');
                }
                setAiMessage(loadingMessage, result.reply || 'No response returned.');
            } catch (error) {
                setAiMessage(
                    loadingMessage,
                    error.message || 'Could not reach Ask AI. Make sure the Flask backend and Gemini dependency are ready.',
                    true
                );
            } finally {
                updateSendState();
            }
        });

        resizeTextarea();
        updateSendState();
        updateEmptyState();
        loadSavedHistory();
    };

    window.switchMonitorView = (view) => {
        // Update active tab
        document.querySelectorAll('.monitor-tab').forEach(tab => tab.classList.remove('active'));
        event.target.classList.add('active');

        // Placeholder: switch map layers based on view
        console.log('Switching to monitor view:', view);
        if (dashMap) setTimeout(() => dashMap.invalidateSize(), 100);
    };

    setupFarmProfileActions();
    setupMapRefreshActions();
    setupFertilizerPredictor();
    setupYieldPredictor();
    setupDiseasePredictor();
    setupAskAiChat();
    checkOnboarding();
});
