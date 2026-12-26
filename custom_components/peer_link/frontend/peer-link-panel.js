/**
 * Peer Link Management Panel for Home Assistant
 * Zero-dependency vanilla Web Component using native HA CSS theme variables.
 */

const TRANSLATIONS = {
  en: {
    appTitle: "Peer Link",
    appSubtitle: "Secure bidirectional sharing between Home Assistant instances",
    addPeer: "Add peer",
    reloadYaml: "Reload YAML",
    refresh: "Refresh",
    loading: "Loading Peer Link…",
    emptyTitle: "No peer connections yet",
    emptyDesc:
      "Connect another Home Assistant instance over a single encrypted WebSocket tunnel — no Long-Lived Access Tokens required.",
    connected: "Connected",
    disconnected: "Offline",
    roleServer: "Server",
    roleClient: "Client",
    managedUi: "UI",
    managedYaml: "YAML",
    uiOverridesBadge: "UI override",
    sharedOutCount: "{n} shared",
    receivedCount: "{n} imported",
    yamlBanner:
      "This peer is defined in YAML, but you can still edit it here. UI changes are stored as overrides and take precedence over YAML until you reset them.",
    yamlOverrideBanner:
      "UI edits are active for this YAML-defined peer. They override its YAML configuration (even after Reload YAML and restarts) until you reset them to YAML.",
    resetYamlOverrides: "Reset to YAML",
    toastOverridesReset: "UI overrides discarded — back to YAML configuration",
    tabExports: "Shared Out",
    tabImports: "Incoming",
    tabConnection: "Connection & YAML",
    exportsIntro:
      "Choose which local entities this Home Assistant exposes to the remote peer. Nothing is shared unless listed here (default-deny).",
    addExport: "Share entity",
    searchExports: "Filter shared entities…",
    noExportsTitle: "Nothing shared with this peer yet",
    noExportsDesc:
      "Click 'Share entity' to pick sensors, lights, switches, thermostats, scripts, or automations with granular permissions.",
    edit: "Edit",
    remove: "Stop sharing",
    modeReadOnly: "Read only",
    modeReadWrite: "Read & Control",
    modeExecute: "Execute",
    modeReadOnlyDesc: "Remote peer can read state and selected attributes. All control calls are blocked.",
    modeReadWriteDesc: "Remote peer can read state and call only the specific actions & limits you allow.",
    modeExecuteDesc: "One-shot button to run a script or trigger an automation.",
    modeUnsupportedRw: "Not supported for this entity domain",
    modeUnsupportedExec: "Only available for scripts and automations",
    targetPlatform: "Remote sees",
    attributesLabel: "Attributes",
    servicesLabel: "Actions",
    boundsLabel: "Limits",
    conditionsEnforced: "Conditions enforced",
    conditionsBypassAllowed: "Conditions bypass allowed",
    missingEntity: "Entity not currently found",
    importsIntro:
      "Browse entities offered by the remote peer and toggle which ones are created locally, or configure wildcard filters.",
    offeredHeading: "Offered by remote peer",
    offeredSummary: "{imported} of {total} imported",
    searchOffered: "Filter remote entities…",
    noOfferedOffline:
      "This peer is currently offline. Once connected, all entities it shares with you will appear here with one-click toggles.",
    noOfferedConnected:
      "The remote peer is connected, but it is not sharing any entities with you yet.",
    importedBadge: "Imported",
    ignoredBadge: "Ignored",
    openEntity: "Open entity",
    filtersHeading: "Import filter rules",
    presetAll: "Accept all",
    presetReadOnly: "Read-only only",
    presetNone: "Block all",
    allowedModesLabel: "Allowed share modes to import",
    includeLabel: "Include patterns (glob, e.g. * or sensor.cabin_*)",
    excludeLabel: "Exclude patterns (always wins over include)",
    addPatternPlaceholder: "Add pattern (e.g. sensor.temp_*)…",
    addBtn: "Add",
    saveFilters: "Save filters",
    pairingInfoTitle: "Pairing details for the remote Client HA",
    pairingUrlLabel: "External WSS URL (internet / HTTPS)",
    pairingLocalUrlLabel: "Local LAN / subnet URL (no internet required)",
    pairingLocalHint: "For direct LAN/subnet ws://, enable 'Allow plain ws://' on both Server and Client.",
    pairingIdLabel: "Expected Client Peer ID (X-Peer-Id)",
    allowedNetworksLabel: "Allowed client IP / subnet CIDRs (server only, optional)",
    allowedNetworksHelp: "Comma-separated IPs or subnets, e.g. 192.168.0.0/24. Leave empty to allow any IP.",
    presetLanOnly: "Private LAN / subnets only (block internet)",
    presetAnyNet: "Allow any IP",
    lanProtectedBadge: "Network restricted",
    netModeLan: "Local network / subnets (LAN only)",
    netModeLanDesc: "No internet exposure. Enables LAN ws:// and blocks public internet IPs.",
    netModeWss: "Internet / HTTPS (WSS)",
    netModeWssDesc: "Encrypted wss:// over your reverse proxy / domain.",
    pairingCodeLabel: "Paste pairing code from Server (optional, auto-fills settings)",
    pairingCodePlaceholder: "PL1:eyJ2Ijox...",
    pairingCodeValid: "Pairing code recognized",
    pairingCodeInvalid: "Invalid pairing code format",
    copyPairingCode: "Copy pairing code",
    pairingReadyTitle: "Server peer created — Pair your Client HA",
    pairingReadyDesc:
      "Copy this one-time pairing code and paste it on the Client Home Assistant when adding Peer Link. For security, this code is only shown now.",
    pairingTargetUrlLabel: "Server URL to include in the pairing code",
    pairingUseLocal: "Local LAN",
    pairingUseExternal: "External WSS",
    done: "Done",
    lastErrorLabel: "Last connection error",
    copy: "Copy",
    copied: "Copied to clipboard",
    connectionHeading: "Connection & naming settings",
    roleLabel: "Connection role",
    roleServerHelp: "This Home Assistant accepts incoming connections from the remote peer.",
    roleClientHelp: "This Home Assistant connects outbound to the remote server.",
    peerIdLabel: "Peer ID",
    peerIdHelp: "Short lowercase ID (a-z, 0-9, _ or -), e.g. cabin or home.",
    secretLabel: "Shared 256-bit secret",
    secretRotateLabel: "Rotate shared secret (leave blank to keep current)",
    secretHelp: "At least 32 characters. Must match on both Home Assistant instances.",
    generateSecret: "Generate",
    urlLabel: "Remote WebSocket URL",
    urlPlaceholder: "wss://remote-ha.example.com/api/peer_link/ws",
    clientIdLabel: "Client Peer ID sent in X-Peer-Id (optional)",
    clientIdHelp: "Must match the Peer ID configured on the server instance (defaults to Peer ID).",
    entityPrefixLabel: "Imported entity name prefix",
    entityPrefixHelp: "Leave blank for no prefix. Example entity name: ",
    allowInsecureLabel: "Allow plain ws:// (only for WireGuard/Tailscale VPN or trusted LAN)",
    saveConnection: "Save connection",
    yamlHeading: "YAML configuration",
    yamlDesc:
      "Prefer Infrastructure-as-Code? Copy this snippet into configuration.yaml and store the shared secret in secrets.yaml.",
    copyYaml: "Copy YAML",
    dangerZoneTitle: "Remove peer connection",
    dangerZoneDesc:
      "Deleting this peer disconnects the tunnel and removes its Peer Link configuration entry.",
    deletePeer: "Delete peer",
    confirmDeleteTitle: "Delete peer '{peer}'?",
    confirmDeleteBody:
      "All entities imported from this peer will stop updating and the link will be closed.",
    cancel: "Cancel",
    save: "Save",
    create: "Create peer",
    delete: "Delete",
    modalAddExportTitle: "Share local entity",
    modalEditExportTitle: "Edit shared entity",
    stepPickEntity: "1. Choose local entity",
    searchEntities: "Search by name, entity ID, or area…",
    domainAll: "All",
    alreadyShared: "Shared",
    noEntitiesMatch: "No matching local entities found.",
    stepChooseMode: "2. Access mode",
    stepPermissions: "3. Granular permissions",
    pickAttributesTitle: "Allowlisted attributes (optional)",
    pickAttributesHelp:
      "State is always shared. Select extra attributes only if needed — sensitive fields like codes/PINs stay off by default.",
    sensitiveWarn: "Sensitive",
    customAttrPlaceholder: "Add custom attribute name…",
    servicesSectionTitle: "Allowed actions & payload parameters",
    servicesSectionHelp:
      "Only checked actions and parameters can be invoked by the remote peer.",
    boundsSectionTitle: "Numeric safety limits (optional)",
    minLabel: "Min",
    maxLabel: "Max",
    automationSafetyTitle: "Automation safety guardrail",
    enforceConditionsLabel: "Enforce local automation conditions (recommended)",
    enforceConditionsHelp:
      "Forces skip_condition: false so the remote peer cannot bypass your safety conditions.",
    modalAddPeerTitle: "Add Peer Link connection",
    toastSaved: "Changes saved",
    toastPeerCreated: "Peer connection created",
    toastPeerDeleted: "Peer connection deleted",
    toastYamlReloaded: "YAML peers reloaded",
    errorPrefix: "Error",
    selectEntityFirst: "Please select an entity first.",
    selectServiceFirst: "Select at least one allowed action for Read & Control mode.",
    loopWarning: "Anti-loop protection blocked re-exporting: {entities}",
    domains: {
      sensor: "Sensors",
      binary_sensor: "Binary sensors",
      light: "Lights",
      switch: "Switches",
      climate: "Climate",
      cover: "Covers",
      lock: "Locks",
      alarm_control_panel: "Alarm",
      script: "Scripts",
      automation: "Automations",
    },
    services: {
      turn_on: "Turn on",
      turn_off: "Turn off",
      set_temperature: "Set temperature",
      set_hvac_mode: "Set HVAC mode",
      set_preset_mode: "Set preset mode",
      set_fan_mode: "Set fan mode",
      open_cover: "Open",
      close_cover: "Close",
      stop_cover: "Stop",
      set_cover_position: "Set position",
      set_cover_tilt_position: "Set tilt position",
      lock: "Lock",
      unlock: "Unlock",
      open: "Open (unlatch)",
      alarm_arm_away: "Arm away",
      alarm_arm_home: "Arm home",
      alarm_arm_night: "Arm night",
      alarm_arm_vacation: "Arm vacation",
      alarm_arm_custom_bypass: "Arm custom bypass",
      alarm_disarm: "Disarm",
      alarm_trigger: "Trigger alarm",
    },
    params: {
      brightness: "Brightness",
      color_temp_kelvin: "Color temperature (K)",
      rgb_color: "RGB color",
      hs_color: "Hue / Saturation",
      temperature: "Target temperature",
      target_temp_low: "Target temp low",
      target_temp_high: "Target temp high",
      hvac_mode: "HVAC mode",
      preset_mode: "Preset mode",
      fan_mode: "Fan mode",
      position: "Position (%)",
      tilt_position: "Tilt position (%)",
      code: "PIN / Code",
    },
  },
  cs: {
    appTitle: "Peer Link",
    appSubtitle: "Bezpečné obousměrné sdílení mezi instancemi Home Assistant",
    addPeer: "Přidat protistranu",
    reloadYaml: "Načíst YAML",
    refresh: "Obnovit",
    loading: "Načítání Peer Link…",
    emptyTitle: "Zatím není nastaveno žádné propojení",
    emptyDesc:
      "Propojte další instanci Home Assistant přes jeden šifrovaný WebSocket tunel — bez sdílení dlouhodobých API tokenů.",
    connected: "Připojeno",
    disconnected: "Odpojeno",
    roleServer: "Server",
    roleClient: "Klient",
    managedUi: "UI",
    managedYaml: "YAML",
    uiOverridesBadge: "Přepis z UI",
    sharedOutCount: "{n} sdíleno",
    receivedCount: "{n} přijato",
    yamlBanner:
      "Toto propojení je definováno v YAML, ale můžete ho zde i upravovat. Změny z UI se uloží jako přepisy a mají přednost před YAML, dokud je nevrátíte na YAML.",
    yamlOverrideBanner:
      "Pro toto YAML propojení jsou aktivní úpravy z UI. Mají přednost před YAML konfigurací (i po načtení YAML a restartu), dokud je nevrátíte na YAML.",
    resetYamlOverrides: "Vrátit na YAML",
    toastOverridesReset: "Přepisy z UI zrušeny — vráceno na YAML konfiguraci",
    tabExports: "Sdíleno ven",
    tabImports: "Přijímáno",
    tabConnection: "Připojení a YAML",
    exportsIntro:
      "Vyberte lokální entity, které tento Home Assistant zpřístupní protistraně. Nic se nesdílí, dokud to zde nepovolíte (výchozí zákaz).",
    addExport: "Sdílet entitu",
    searchExports: "Filtrovat sdílené entity…",
    noExportsTitle: "S touto protistranou zatím nic nesdílíte",
    noExportsDesc:
      "Klikněte na „Sdílet entitu“ a vyberte senzory, světla, vypínače, termostaty, skripty nebo automatizace s přesnými oprávněními.",
    edit: "Upravit",
    remove: "Zrušit sdílení",
    modeReadOnly: "Jen pro čtení",
    modeReadWrite: "Čtení a ovládání",
    modeExecute: "Spustit",
    modeReadOnlyDesc: "Protistrana pouze čte stav a vybrané atributy. Jakékoli ovládání je zakázáno.",
    modeReadWriteDesc: "Protistrana čte stav a může volat jen konkrétní akce a rozsahy, které povolíte.",
    modeExecuteDesc: "Jednorázové tlačítko pro spuštění skriptu nebo automatizace.",
    modeUnsupportedRw: "Pro tento typ entity není podporováno",
    modeUnsupportedExec: "Dostupné pouze pro skripty a automatizace",
    targetPlatform: "Protistrana uvidí",
    attributesLabel: "Atributy",
    servicesLabel: "Akce",
    boundsLabel: "Limity",
    conditionsEnforced: "Podmínky vynuceny",
    conditionsBypassAllowed: "Přeskočení podmínek povoleno",
    missingEntity: "Entita momentálně neexistuje",
    importsIntro:
      "Prohlédněte si entity nabízené protistranou a přepínači určete, které se mají vytvořit lokálně, nebo nastavte filtrovací vzory.",
    offeredHeading: "Nabízeno protistranou",
    offeredSummary: "Přijato {imported} z {total}",
    searchOffered: "Filtrovat entity protistrany…",
    noOfferedOffline:
      "Protistrana je momentálně odpojená. Jakmile se připojí, zobrazí se zde všechny jí nabízené entity s přepínači pro příjem.",
    noOfferedConnected:
      "Protistrana je připojená, ale zatím s vámi nesdílí žádné entity.",
    importedBadge: "Přijato",
    ignoredBadge: "Ignorováno",
    openEntity: "Otevřít entitu",
    filtersHeading: "Pravidla filtru příjmu",
    presetAll: "Přijímat vše",
    presetReadOnly: "Jen pro čtení",
    presetNone: "Nic nepřijímat",
    allowedModesLabel: "Povolené režimy sdílení k příjmu",
    includeLabel: "Vzory pro příjem (glob, např. * nebo sensor.chalupa_*)",
    excludeLabel: "Vzory k vyloučení (mají vždy přednost před příjmem)",
    addPatternPlaceholder: "Přidat vzor (např. sensor.teplota_*)…",
    addBtn: "Přidat",
    saveFilters: "Uložit filtry",
    pairingInfoTitle: "Údaje pro spárování na klientském Home Assistantu",
    pairingUrlLabel: "Externí WSS URL (internet / HTTPS)",
    pairingLocalUrlLabel: "Lokální LAN / podsíťová URL (bez internetu)",
    pairingLocalHint: "Pro přímé lokální ws:// mezi podsítěmi povolte „Povolit nešifrované ws://“ na serveru i klientovi.",
    pairingIdLabel: "Očekávané ID klienta (X-Peer-Id)",
    allowedNetworksLabel: "Povolené IP / podsítě klienta (jen server, volitelné)",
    allowedNetworksHelp: "IP adresy nebo rozsahy CIDR oddělené čárkou, např. 192.168.0.0/24. Prázdné = bez IP omezení.",
    presetLanOnly: "Pouze lokální síť / podsítě (blokovat internet)",
    presetAnyNet: "Povolit jakoukoli IP",
    lanProtectedBadge: "Omezeno na vybrané sítě",
    netModeLan: "Lokální síť / podsítě (bez internetu)",
    netModeLanDesc: "Není potřeba vystavovat do internetu. Povolí lokální ws:// a zablokuje přístup z veřejného internetu.",
    netModeWss: "Internet / HTTPS (WSS)",
    netModeWssDesc: "Šifrované wss:// přes reverse proxy / doménu.",
    pairingCodeLabel: "Vložit párovací kód ze serveru (volitelné, vše vyplní automaticky)",
    pairingCodePlaceholder: "PL1:eyJ2Ijox...",
    pairingCodeValid: "Párovací kód rozpoznán",
    pairingCodeInvalid: "Neplatný formát párovacího kódu",
    copyPairingCode: "Kopírovat párovací kód",
    pairingReadyTitle: "Server vytvořen — Spárujte klientský Home Assistant",
    pairingReadyDesc:
      "Zkopírujte tento jednorázový párovací kód a vložte jej na klientském Home Assistantu při přidávání Peer Link. Z bezpečnostních důvodů se zobrazuje jen teď.",
    pairingTargetUrlLabel: "URL serveru v párovacím kódu",
    pairingUseLocal: "Lokální LAN",
    pairingUseExternal: "Externí WSS",
    done: "Hotovo",
    lastErrorLabel: "Poslední chyba spojení",
    copy: "Kopírovat",
    copied: "Zkopírováno do schránky",
    connectionHeading: "Nastavení připojení a pojmenování",
    roleLabel: "Role připojení",
    roleServerHelp: "Tento Home Assistant přijímá příchozí spojení z protistrany.",
    roleClientHelp: "Tento Home Assistant se sám připojuje na vzdálený server.",
    peerIdLabel: "ID protistrany",
    peerIdHelp: "Krátký identifikátor malými písmeny (a-z, 0-9, _ nebo -), např. chalupa nebo domov.",
    secretLabel: "Sdílený 256bitový klíč",
    secretRotateLabel: "Změnit sdílený klíč (ponechte prázdné pro zachování stávajícího)",
    secretHelp: "Minimálně 32 znaků. Na obou instancích Home Assistant musí být stejný.",
    generateSecret: "Vygenerovat",
    urlLabel: "Vzdálená WebSocket URL",
    urlPlaceholder: "wss://vzdaleny-ha.example.cz/api/peer_link/ws",
    clientIdLabel: "ID klienta v hlavičce X-Peer-Id (volitelné)",
    clientIdHelp: "Musí odpovídat ID protistrany nastavenému na serveru (výchozí je ID protistrany).",
    entityPrefixLabel: "Předpona názvu importovaných entit",
    entityPrefixHelp: "Ponechte prázdné bez předpony. Ukázka názvu entity: ",
    allowInsecureLabel: "Povolit nešifrované ws:// (pouze pro WireGuard/Tailscale VPN nebo lokální síť)",
    saveConnection: "Uložit připojení",
    yamlHeading: "YAML konfigurace",
    yamlDesc:
      "Preferujete správu přes YAML? Zkopírujte tuto konfiguraci do configuration.yaml a sdílený klíč uložte do secrets.yaml.",
    copyYaml: "Kopírovat YAML",
    dangerZoneTitle: "Odstranit propojení",
    dangerZoneDesc:
      "Smazáním se ukončí tunel a odebere konfigurace této protistrany z Peer Link.",
    deletePeer: "Smazat protistranu",
    confirmDeleteTitle: "Smazat protistranu „{peer}“?",
    confirmDeleteBody:
      "Všechny entity převzaté z této protistrany se přestanou aktualizovat a spojení bude ukončeno.",
    cancel: "Zrušit",
    save: "Uložit",
    create: "Vytvořit propojení",
    delete: "Smazat",
    modalAddExportTitle: "Sdílet lokální entitu",
    modalEditExportTitle: "Upravit sdílenou entitu",
    stepPickEntity: "1. Vyberte lokální entitu",
    searchEntities: "Hledat podle názvu, entity_id nebo oblasti…",
    domainAll: "Vše",
    alreadyShared: "Sdíleno",
    noEntitiesMatch: "Žádné odpovídající lokální entity nebyly nalezeny.",
    stepChooseMode: "2. Režim přístupu",
    stepPermissions: "3. Podrobná oprávnění",
    pickAttributesTitle: "Povolené atributy (volitelné)",
    pickAttributesHelp:
      "Hlavní stav entity se sdílí vždy. Další atributy zaškrtněte jen pokud jsou potřeba — citlivá pole (PIN/kódy) jsou ve výchozím stavu vypnutá.",
    sensitiveWarn: "Citlivé",
    customAttrPlaceholder: "Přidat vlastní název atributu…",
    servicesSectionTitle: "Povolené akce a parametry",
    servicesSectionHelp:
      "Protistrana může volat pouze zde zaškrtnuté akce a parametry.",
    boundsSectionTitle: "Bezpečnostní číselné limity (volitelné)",
    minLabel: "Min",
    maxLabel: "Max",
    automationSafetyTitle: "Bezpečnostní pojistka automatizace",
    enforceConditionsLabel: "Vynutit lokální podmínky automatizace (doporučeno)",
    enforceConditionsHelp:
      "Vynutí skip_condition: false, takže protistrana nemůže obejít vaše bezpečnostní podmínky.",
    modalAddPeerTitle: "Přidat propojení Peer Link",
    toastSaved: "Změny uloženy",
    toastPeerCreated: "Propojení vytvořeno",
    toastPeerDeleted: "Propojení odstraněno",
    toastYamlReloaded: "YAML propojení byla znovu načtena",
    errorPrefix: "Chyba",
    selectEntityFirst: "Nejprve prosím vyberte entitu.",
    selectServiceFirst: "Pro režim Čtení a ovládání vyberte alespoň jednu povolenou akci.",
    loopWarning: "Ochrana proti smyčce zablokovala znovusdílení: {entities}",
    domains: {
      sensor: "Senzory",
      binary_sensor: "Binární",
      light: "Světla",
      switch: "Vypínače",
      climate: "Klimatizace",
      cover: "Žaluzie",
      lock: "Zámky",
      alarm_control_panel: "Alarm",
      script: "Skripty",
      automation: "Automatizace",
    },
    services: {
      turn_on: "Zapnout",
      turn_off: "Vypnout",
      set_temperature: "Nastavit teplotu",
      set_hvac_mode: "Nastavit režim vytápění/chlazení",
      set_preset_mode: "Nastavit předvolbu",
      set_fan_mode: "Nastavit ventilátor",
      open_cover: "Otevřít",
      close_cover: "Zavřít",
      stop_cover: "Zastavit",
      set_cover_position: "Nastavit polohu",
      set_cover_tilt_position: "Nastavit náklon",
      lock: "Zamknout",
      unlock: "Odemknout",
      open: "Otevřít západku",
      alarm_arm_away: "Zastřežit (nepřítomnost)",
      alarm_arm_home: "Zastřežit (doma)",
      alarm_arm_night: "Zastřežit (noc)",
      alarm_arm_vacation: "Zastřežit (dovolená)",
      alarm_arm_custom_bypass: "Zastřežit (vlastní)",
      alarm_disarm: "Odstřežit",
      alarm_trigger: "Spustit poplach",
    },
    params: {
      brightness: "Jas",
      color_temp_kelvin: "Teplota barvy (K)",
      rgb_color: "RGB barva",
      hs_color: "Odstín / Sytost",
      temperature: "Cílová teplota",
      target_temp_low: "Dolní cílová teplota",
      target_temp_high: "Horní cílová teplota",
      hvac_mode: "Režim HVAC",
      preset_mode: "Předvolba",
      fan_mode: "Režim ventilátoru",
      position: "Poloha (%)",
      tilt_position: "Náklon (%)",
      code: "PIN / Kód",
    },
  },
};

const DOMAIN_ICONS = {
  sensor: "mdi:eye",
  binary_sensor: "mdi:checkbox-marked-circle-outline",
  light: "mdi:lightbulb",
  switch: "mdi:toggle-switch",
  climate: "mdi:thermostat",
  cover: "mdi:window-shutter",
  lock: "mdi:lock",
  alarm_control_panel: "mdi:shield-home",
  script: "mdi:script-text-play",
  automation: "mdi:robot",
  button: "mdi:gesture-tap-button",
  sun: "mdi:white-balance-sunny",
  person: "mdi:account",
  device_tracker: "mdi:map-marker",
  weather: "mdi:weather-partly-cloudy",
  media_player: "mdi:speaker",
};

const FILTER_DOMAINS = [
  "all",
  "sensor",
  "binary_sensor",
  "light",
  "switch",
  "climate",
  "cover",
  "lock",
  "alarm_control_panel",
  "script",
  "automation",
];

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function generateSecret256() {
  const bytes = new Uint8Array(32);
  crypto.getRandomValues(bytes);
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function encodePairingCode({ url, client_id, secret, allow_insecure_ws }) {
  const json = JSON.stringify({
    v: 1,
    url,
    client_id,
    secret,
    ws: Boolean(allow_insecure_ws),
  });
  const bytes = new TextEncoder().encode(json);
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  const b64 = btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  return `PL1:${b64}`;
}

function decodePairingCodeClient(raw) {
  const text = String(raw || "").trim();
  if (!text.startsWith("PL1:")) return null;
  try {
    let b64 = text.slice(4).trim().replace(/-/g, "+").replace(/_/g, "/");
    while (b64.length % 4) b64 += "=";
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const obj = JSON.parse(new TextDecoder().decode(bytes));
    if (!obj || obj.v !== 1 || !obj.url || !obj.client_id || !obj.secret) return null;
    return obj;
  } catch {
    return null;
  }
}

function parseNetworkList(raw) {
  return String(raw || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function domainIcon(domain, fallbackIcon) {
  if (fallbackIcon && typeof fallbackIcon === "string") return fallbackIcon;
  return DOMAIN_ICONS[domain] || "mdi:cube-outline";
}

class PeerLinkPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });

    this._hass = null;
    this._narrow = false;
    this._lang = "en";
    this._initialized = false;
    this._unsubPromise = null;
    this._refreshTimer = null;

    this._loading = true;
    this._busy = false;
    this._error = "";
    this._toast = "";
    this._toastTimer = null;

    this._peers = [];
    this._meta = {
      ws_endpoint: "/api/peer_link/ws",
      local_ws_url: null,
      external_ws_url: null,
      private_lan_networks: [
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "fc00::/7",
        "fe80::/10",
        "127.0.0.0/8",
        "::1/128",
      ],
      rw_domains: [],
      execute_domains: [],
      default_rw_services: {},
      domain_service_catalog: {},
      valid_modes: ["read_only", "read_write", "execute"],
    };
    this._localEntities = null;
    this._selectedEntryId = null;
    this._activeTab = "exports";
    this._exportsSearch = "";
    this._offeredSearch = "";

    // Draft import filters for selected peer
    this._importDraft = null;
    this._importDraftEntryId = null;

    // Draft connection form for selected peer
    this._connDraft = null;
    this._connDraftEntryId = null;

    // Active modal state: null | { type: 'export', ... } | { type: 'addPeer', ... } | { type: 'deletePeer', ... }
    this._modal = null;
  }

  set hass(hass) {
    const prevLang = this._lang;
    this._hass = hass;
    const rawLang = (hass && (hass.language || (hass.locale && hass.locale.language))) || "en";
    this._lang = rawLang.toLowerCase().startsWith("cs") ? "cs" : "en";

    const menuBtn = this.shadowRoot && this.shadowRoot.querySelector("ha-menu-button");
    if (menuBtn) {
      menuBtn.hass = hass;
      menuBtn.narrow = this._narrow;
    }

    if (!this._initialized && this.isConnected && hass) {
      this._initialized = true;
      this._render();
      this._subscribeAndLoad();
    } else if (prevLang !== this._lang && this._initialized) {
      this._render();
    }
  }

  set narrow(val) {
    this._narrow = Boolean(val);
    const menuBtn = this.shadowRoot && this.shadowRoot.querySelector("ha-menu-button");
    if (menuBtn) menuBtn.narrow = this._narrow;
  }

  set panel(val) {
    this._panel = val;
  }

  connectedCallback() {
    this._render();
    if (this._hass && !this._initialized) {
      this._initialized = true;
      this._subscribeAndLoad();
    }
  }

  disconnectedCallback() {
    if (this._refreshTimer) {
      clearTimeout(this._refreshTimer);
      this._refreshTimer = null;
    }
    if (this._unsubPromise) {
      this._unsubPromise.then((unsub) => {
        if (typeof unsub === "function") unsub();
      }).catch(() => {});
      this._unsubPromise = null;
    }
    this._initialized = false;
  }

  _t(key, vars) {
    const dict = TRANSLATIONS[this._lang] || TRANSLATIONS.en;
    let text = dict[key] ?? TRANSLATIONS.en[key] ?? key;
    if (vars) {
      for (const [k, v] of Object.entries(vars)) {
        text = text.replace(`{${k}}`, String(v));
      }
    }
    return text;
  }

  _tMap(group, key) {
    const dict = TRANSLATIONS[this._lang] || TRANSLATIONS.en;
    return (
      (dict[group] && dict[group][key]) ||
      (TRANSLATIONS.en[group] && TRANSLATIONS.en[group][key]) ||
      key
    );
  }

  _modeLabel(mode) {
    if (mode === "read_only") return this._t("modeReadOnly");
    if (mode === "read_write") return this._t("modeReadWrite");
    if (mode === "execute") return this._t("modeExecute");
    return mode;
  }

  _showToast(msg) {
    this._toast = msg;
    if (this._toastTimer) clearTimeout(this._toastTimer);
    this._render();
    this._toastTimer = setTimeout(() => {
      this._toast = "";
      this._render();
    }, 3200);
  }

  async _copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      this._showToast(this._t("copied"));
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      this._showToast(this._t("copied"));
    }
  }

  async _subscribeAndLoad() {
    await this._loadData();
    if (this._hass && this._hass.connection && !this._unsubPromise) {
      this._unsubPromise = this._hass.connection
        .subscribeMessage(
          () => {
            if (this._refreshTimer) clearTimeout(this._refreshTimer);
            this._refreshTimer = setTimeout(() => this._loadData({ silent: true }), 250);
          },
          { type: "peer_link/subscribe" }
        )
        .catch(() => null);
    }
  }

  async _loadData({ silent = false } = {}) {
    if (!this._hass) return;
    if (!silent) {
      this._loading = true;
      this._error = "";
      this._render();
    }
    try {
      const res = await this._hass.callWS({ type: "peer_link/list" });
      this._peers = res.peers || [];
      this._meta = {
        ws_endpoint: res.ws_endpoint || "/api/peer_link/ws",
        local_ws_url: res.local_ws_url || null,
        external_ws_url: res.external_ws_url || null,
        private_lan_networks: res.private_lan_networks || this._meta.private_lan_networks,
        rw_domains: res.rw_domains || [],
        execute_domains: res.execute_domains || [],
        default_rw_services: res.default_rw_services || {},
        domain_service_catalog: res.domain_service_catalog || {},
        valid_modes: res.valid_modes || ["read_only", "read_write", "execute"],
      };
      if (
        !this._selectedEntryId ||
        !this._peers.some((p) => p.entry_id === this._selectedEntryId)
      ) {
        this._selectedEntryId = this._peers.length ? this._peers[0].entry_id : null;
      }
      this._syncDraftsForSelected({ force: !silent });
      this._loading = false;
      this._render();
    } catch (err) {
      this._loading = false;
      this._error = (err && err.message) || String(err);
      this._render();
    }
  }

  async _ensureLocalEntities() {
    if (!this._hass) return [];
    const res = await this._hass.callWS({ type: "peer_link/local_entities" });
    this._localEntities = res.entities || [];
    return this._localEntities;
  }

  _selectedPeer() {
    return this._peers.find((p) => p.entry_id === this._selectedEntryId) || null;
  }

  _syncDraftsForSelected({ force = false } = {}) {
    const peer = this._selectedPeer();
    if (!peer) {
      this._importDraft = null;
      this._importDraftEntryId = null;
      this._connDraft = null;
      this._connDraftEntryId = null;
      return;
    }
    if (force || this._importDraftEntryId !== peer.entry_id) {
      this._importDraftEntryId = peer.entry_id;
      this._importDraft = {
        include: [...(peer.imports.include || [])],
        exclude: [...(peer.imports.exclude || [])],
        allowed_modes: [...(peer.imports.allowed_modes || [])],
      };
    }
    if (force || this._connDraftEntryId !== peer.entry_id) {
      this._connDraftEntryId = peer.entry_id;
      this._connDraft = {
        role: peer.role,
        url: peer.url || "",
        client_id: peer.client_id === peer.peer_id ? "" : peer.client_id || "",
        entity_prefix: peer.entity_prefix || "",
        allow_insecure_ws: Boolean(peer.allow_insecure_ws),
        allowed_networks: (peer.allowed_networks || []).join(", "),
        secret: "",
      };
    }
  }

  _openMoreInfo(entityId) {
    if (!entityId) return;
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        bubbles: true,
        composed: true,
        detail: { entityId },
      })
    );
  }

  // ---- Actions ----

  async _handleReloadYaml() {
    this._busy = true;
    this._render();
    try {
      await this._hass.callWS({ type: "peer_link/reload_yaml" });
      this._showToast(this._t("toastYamlReloaded"));
      await this._loadData({ silent: true });
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _resetYamlOverrides() {
    const peer = this._selectedPeer();
    if (!peer || peer.managed_by !== "yaml") return;
    this._busy = true;
    this._error = "";
    this._render();
    try {
      await this._hass.callWS({
        type: "peer_link/reset_overrides",
        entry_id: peer.entry_id,
      });
      this._showToast(this._t("toastOverridesReset"));
      await this._loadData();
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _defaultServerUrls() {
    const wsProto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const browserUrl = `${wsProto}//${window.location.host}${this._meta.ws_endpoint}`;
    const localUrl =
      this._meta.local_ws_url ||
      (browserUrl.startsWith("ws://") ? browserUrl : `ws://<LAN-IP>:8123${this._meta.ws_endpoint}`);
    const externalUrl =
      this._meta.external_ws_url ||
      (browserUrl.startsWith("wss://") ? browserUrl : "");
    return { localUrl, externalUrl };
  }

  async _openAddPeerModal() {
    this._error = "";
    this._modal = {
      type: "addPeer",
      role: "server",
      netMode: "lan",
      peer_id: "",
      secret: generateSecret256(),
      url: "",
      client_id: "",
      entity_prefix: "",
      allow_insecure_ws: true,
      allowed_networks: (this._meta.private_lan_networks || []).join(", "),
      pairing_code: "",
      error: "",
    };
    this._render();
  }

  async _submitAddPeer() {
    const m = this._modal;
    if (!m || m.type !== "addPeer") return;
    this._busy = true;
    m.error = "";
    this._render();
    try {
      const pairingCode = m.role === "client" ? (m.pairing_code || "").trim() : "";
      const payload = {
        type: "peer_link/create_peer",
        peer_id: m.peer_id.trim(),
        role: m.role,
        secret: m.secret.trim(),
        url: m.role === "client" ? m.url.trim() : "",
        client_id: m.role === "client" ? m.client_id.trim() : "",
        entity_prefix: m.entity_prefix.trim(),
        allow_insecure_ws: Boolean(m.allow_insecure_ws),
        allowed_networks: m.role === "server" ? parseNetworkList(m.allowed_networks) : [],
        pairing_code: pairingCode,
      };
      const res = await this._hass.callWS(payload);
      const createdPeerId = (res && res.peer_id) || m.peer_id.trim();
      const createdSecret = m.secret.trim();
      const createdAllowWs = Boolean(m.allow_insecure_ws);
      const createdRole = m.role;
      if (res && res.entry_id) this._selectedEntryId = res.entry_id;

      if (createdRole === "server" && createdSecret) {
        const { localUrl, externalUrl } = this._defaultServerUrls();
        const preferLocal = createdAllowWs || !externalUrl;
        this._modal = {
          type: "pairingReady",
          peer_id: createdPeerId,
          secret: createdSecret,
          allow_insecure_ws: createdAllowWs,
          localUrl,
          externalUrl,
          targetUrl: preferLocal ? localUrl : externalUrl,
        };
      } else {
        this._modal = null;
      }
      this._showToast(this._t("toastPeerCreated"));
      await this._loadData({ silent: true });
    } catch (err) {
      m.error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _submitUpdateConnection() {
    const peer = this._selectedPeer();
    const d = this._connDraft;
    if (!peer || !d) return;
    this._busy = true;
    this._error = "";
    this._render();
    try {
      await this._hass.callWS({
        type: "peer_link/update_connection",
        entry_id: peer.entry_id,
        role: d.role,
        secret: d.secret.trim(),
        url: d.role === "client" ? d.url.trim() : "",
        client_id: d.role === "client" ? d.client_id.trim() : "",
        entity_prefix: d.entity_prefix.trim(),
        allow_insecure_ws: Boolean(d.allow_insecure_ws),
        allowed_networks: d.role === "server" ? parseNetworkList(d.allowed_networks) : [],
      });
      d.secret = "";
      this._showToast(this._t("toastSaved"));
      setTimeout(() => this._loadData({ silent: true }), 400);
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _confirmDeletePeer() {
    const m = this._modal;
    if (!m || m.type !== "deletePeer") return;
    this._busy = true;
    this._render();
    try {
      await this._hass.callWS({
        type: "peer_link/delete_peer",
        entry_id: m.entry_id,
      });
      this._modal = null;
      this._selectedEntryId = null;
      this._showToast(this._t("toastPeerDeleted"));
      await this._loadData({ silent: true });
    } catch (err) {
      this._error = (err && err.message) || String(err);
      this._modal = null;
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _openExportModal(existingRule = null) {
    this._error = "";
    this._busy = true;
    this._render();
    try {
      await this._ensureLocalEntities();
      const entityId = existingRule ? existingRule.entity_id : "";
      const domain = entityId.includes(".") ? entityId.split(".")[0] : "";
      const mode = existingRule ? existingRule.mode : "read_only";
      const services = {};
      if (existingRule && existingRule.allowed_services) {
        for (const [svc, keys] of Object.entries(existingRule.allowed_services)) {
          services[svc] = new Set(keys || []);
        }
      }
      const bounds = {};
      if (existingRule && existingRule.bounds) {
        for (const [k, b] of Object.entries(existingRule.bounds)) {
          bounds[k] = {
            min: b.min !== undefined && b.min !== null ? String(b.min) : "",
            max: b.max !== undefined && b.max !== null ? String(b.max) : "",
          };
        }
      }
      this._modal = {
        type: "export",
        isEdit: Boolean(existingRule),
        entity_id: entityId,
        domain,
        mode,
        attributes: new Set((existingRule && existingRule.attributes) || []),
        services,
        bounds,
        enforce_conditions: existingRule
          ? existingRule.enforce_skip_condition_false !== false
          : true,
        search: "",
        domainFilter: "all",
        customAttr: "",
        error: "",
      };
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _selectEntityInModal(entityId) {
    const m = this._modal;
    if (!m || m.type !== "export") return;
    const entity = (this._localEntities || []).find((e) => e.entity_id === entityId);
    if (!entity) return;

    const peer = this._selectedPeer();
    const existing =
      peer && (peer.exports || []).find((ex) => ex.entity_id === entityId);

    m.entity_id = entityId;
    m.domain = entity.domain;
    m.error = "";
    if (existing) {
      m.mode = existing.mode;
      m.attributes = new Set(existing.attributes || []);
      m.services = {};
      for (const [svc, keys] of Object.entries(existing.allowed_services || {})) {
        m.services[svc] = new Set(keys || []);
      }
      m.bounds = {};
      for (const [k, b] of Object.entries(existing.bounds || {})) {
        m.bounds[k] = {
          min: b.min !== undefined && b.min !== null ? String(b.min) : "",
          max: b.max !== undefined && b.max !== null ? String(b.max) : "",
        };
      }
      m.enforce_conditions = existing.enforce_skip_condition_false !== false;
    } else {
      m.mode = entity.supported_modes.includes("execute")
        ? "execute"
        : "read_only";
      m.attributes = new Set();
      m.services = {};
      m.bounds = {};
      m.enforce_conditions = true;
    }
    this._render();
  }

  _setModeInModal(mode) {
    const m = this._modal;
    if (!m || m.type !== "export") return;
    m.mode = mode;
    m.error = "";
    if (mode === "read_write" && Object.keys(m.services).length === 0) {
      const defaults = this._meta.default_rw_services[m.domain] || {};
      for (const [svc, keys] of Object.entries(defaults)) {
        m.services[svc] = new Set(keys || []);
      }
    }
    this._render();
  }

  async _submitExportModal() {
    const peer = this._selectedPeer();
    const m = this._modal;
    if (!peer || !m || m.type !== "export") return;

    if (!m.entity_id) {
      m.error = this._t("selectEntityFirst");
      this._render();
      return;
    }

    const rule = {
      entity_id: m.entity_id,
      mode: m.mode,
      attributes: Array.from(m.attributes),
    };

    if (m.mode === "read_write") {
      const allowedServices = {};
      for (const [svc, keySet] of Object.entries(m.services)) {
        allowedServices[svc] = Array.from(keySet);
      }
      if (Object.keys(allowedServices).length === 0) {
        m.error = this._t("selectServiceFirst");
        this._render();
        return;
      }
      rule.allowed_services = allowedServices;

      const cleanBounds = {};
      for (const [param, b] of Object.entries(m.bounds)) {
        const entry = {};
        if (b.min !== "" && b.min !== null && b.min !== undefined) {
          entry.min = Number(b.min);
        }
        if (b.max !== "" && b.max !== null && b.max !== undefined) {
          entry.max = Number(b.max);
        }
        if (Object.keys(entry).length > 0) cleanBounds[param] = entry;
      }
      if (Object.keys(cleanBounds).length > 0) {
        rule.bounds = cleanBounds;
      }
    } else if (m.mode === "execute" && m.domain === "automation") {
      if (m.enforce_conditions) {
        rule.force_skip_condition = false;
      } else {
        rule.allow_skip_condition = true;
      }
    }

    const nextExports = (peer.exports || [])
      .filter((ex) => ex.entity_id !== rule.entity_id)
      .map((ex) => this._cleanExportRule(ex));
    nextExports.push(rule);

    this._busy = true;
    m.error = "";
    this._render();
    try {
      await this._hass.callWS({
        type: "peer_link/set_exports",
        entry_id: peer.entry_id,
        exports: nextExports,
      });
      this._modal = null;
      this._showToast(this._t("toastSaved"));
      setTimeout(() => this._loadData({ silent: true }), 400);
    } catch (err) {
      m.error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _removeExport(entityId) {
    const peer = this._selectedPeer();
    if (!peer) return;
    const nextExports = (peer.exports || [])
      .filter((ex) => ex.entity_id !== entityId)
      .map((ex) => this._cleanExportRule(ex));

    this._busy = true;
    this._error = "";
    this._render();
    try {
      await this._hass.callWS({
        type: "peer_link/set_exports",
        entry_id: peer.entry_id,
        exports: nextExports,
      });
      this._showToast(this._t("toastSaved"));
      setTimeout(() => this._loadData({ silent: true }), 400);
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  _cleanExportRule(ex) {
    const out = {
      entity_id: ex.entity_id,
      mode: ex.mode,
    };
    if (ex.attributes && ex.attributes.length) out.attributes = [...ex.attributes];
    if (ex.mode === "read_write") {
      out.allowed_services = ex.allowed_services || {};
      if (ex.bounds && Object.keys(ex.bounds).length) out.bounds = ex.bounds;
    }
    if (ex.mode === "execute" && ex.entity_id.startsWith("automation.")) {
      if (ex.enforce_skip_condition_false === false) {
        out.allow_skip_condition = true;
      } else {
        out.force_skip_condition = false;
      }
    }
    return out;
  }

  async _saveImportDraft(draftOverride = null) {
    const peer = this._selectedPeer();
    const draft = draftOverride || this._importDraft;
    if (!peer || !draft) return;
    this._busy = true;
    this._error = "";
    this._render();
    try {
      await this._hass.callWS({
        type: "peer_link/set_imports",
        entry_id: peer.entry_id,
        include: draft.include,
        exclude: draft.exclude,
        allowed_modes: draft.allowed_modes,
      });
      this._importDraft = {
        include: [...draft.include],
        exclude: [...draft.exclude],
        allowed_modes: [...draft.allowed_modes],
      };
      this._showToast(this._t("toastSaved"));
      setTimeout(() => this._loadData({ silent: true }), 400);
    } catch (err) {
      this._error = (err && err.message) || String(err);
    } finally {
      this._busy = false;
      this._render();
    }
  }

  async _toggleOfferedEntity(item) {
    const peer = this._selectedPeer();
    if (!peer) return;

    const include = [...(peer.imports.include || [])];
    const exclude = [...(peer.imports.exclude || [])];
    const allowedModes = [...(peer.imports.allowed_modes || [])];

    if (item.imported) {
      // Turn OFF: remove explicit include if present, add exact entity_id to exclude
      const idxInc = include.indexOf(item.entity_id);
      if (idxInc !== -1) include.splice(idxInc, 1);
      if (!exclude.includes(item.entity_id)) exclude.push(item.entity_id);
    } else {
      // Turn ON: remove exact exclude, ensure mode is allowed, ensure matched by include
      const idxExc = exclude.indexOf(item.entity_id);
      if (idxExc !== -1) exclude.splice(idxExc, 1);
      if (!allowedModes.includes(item.mode)) allowedModes.push(item.mode);
      if (!include.includes("*") && !include.includes(item.entity_id)) {
        include.push(item.entity_id);
      }
    }

    await this._saveImportDraft({
      include,
      exclude,
      allowed_modes: allowedModes,
    });
  }

  // ---- Rendering ----

  _render() {
    if (!this.shadowRoot) return;
    const peer = this._selectedPeer();
    const hasYaml = this._peers.some((p) => p.managed_by === "yaml");

    this.shadowRoot.innerHTML = `
      <style>${this._styles()}</style>
      <div class="app">
        <header class="topbar">
          <div class="topbar-left">
            <ha-menu-button></ha-menu-button>
            <div class="brand">
              <ha-icon icon="mdi:lan-connect" class="brand-icon"></ha-icon>
              <div>
                <div class="brand-title">${escapeHtml(this._t("appTitle"))}</div>
                <div class="brand-sub">${escapeHtml(this._t("appSubtitle"))}</div>
              </div>
            </div>
          </div>
          <div class="topbar-actions">
            ${
              hasYaml
                ? `<button class="btn btn-secondary" data-action="reload-yaml" ${this._busy ? "disabled" : ""}>
                    <ha-icon icon="mdi:file-refresh-outline"></ha-icon>
                    <span>${escapeHtml(this._t("reloadYaml"))}</span>
                  </button>`
                : ""
            }
            <button class="btn btn-icon" data-action="refresh" title="${escapeHtml(this._t("refresh"))}" ${this._busy ? "disabled" : ""}>
              <ha-icon icon="mdi:refresh"></ha-icon>
            </button>
            <button class="btn btn-primary" data-action="open-add-peer" ${this._busy ? "disabled" : ""}>
              <ha-icon icon="mdi:plus"></ha-icon>
              <span>${escapeHtml(this._t("addPeer"))}</span>
            </button>
          </div>
        </header>

        <main class="container">
          ${
            this._error
              ? `<div class="alert alert-error">
                  <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
                  <span><strong>${escapeHtml(this._t("errorPrefix"))}:</strong> ${escapeHtml(this._error)}</span>
                  <button class="alert-close" data-action="clear-error">×</button>
                </div>`
              : ""
          }

          ${
            this._loading
              ? `<div class="empty-card"><div class="spinner"></div><p>${escapeHtml(this._t("loading"))}</p></div>`
              : this._peers.length === 0
                ? this._renderEmptyState()
                : `${this._renderPeerStrip()}${peer ? this._renderPeerWorkspace(peer) : ""}`
          }
        </main>

        ${this._modal ? this._renderModal() : ""}
        ${this._toast ? `<div class="toast">${escapeHtml(this._toast)}</div>` : ""}
      </div>
    `;

    // Bind hass/narrow onto ha-menu-button
    const menuBtn = this.shadowRoot.querySelector("ha-menu-button");
    if (menuBtn && this._hass) {
      menuBtn.hass = this._hass;
      menuBtn.narrow = this._narrow;
    }

    this._bindEvents();
  }

  _renderEmptyState() {
    return `
      <div class="empty-card">
        <ha-icon icon="mdi:lan-connect" class="empty-icon"></ha-icon>
        <h2>${escapeHtml(this._t("emptyTitle"))}</h2>
        <p>${escapeHtml(this._t("emptyDesc"))}</p>
        <button class="btn btn-primary btn-lg" data-action="open-add-peer">
          <ha-icon icon="mdi:plus"></ha-icon>
          <span>${escapeHtml(this._t("addPeer"))}</span>
        </button>
      </div>
    `;
  }

  _renderPeerStrip() {
    const cards = this._peers
      .map((p) => {
        const selected = p.entry_id === this._selectedEntryId;
        const importedCount = (p.remote_offered || []).filter((r) => r.imported).length;
        return `
          <button class="peer-card ${selected ? "selected" : ""}" data-select-peer="${escapeHtml(p.entry_id)}">
            <div class="peer-card-top">
              <span class="status-dot ${p.connected ? "online" : "offline"}"></span>
              <span class="peer-name">${escapeHtml(p.peer_id)}</span>
              <span class="pill pill-muted">${escapeHtml(p.role === "server" ? this._t("roleServer") : this._t("roleClient"))}</span>
              ${
                p.managed_by === "yaml"
                  ? `<span class="pill pill-yaml">${escapeHtml(this._t("managedYaml"))}</span>`
                  : ""
              }
              ${
                p.has_ui_overrides
                  ? `<span class="pill pill-override">${escapeHtml(this._t("uiOverridesBadge"))}</span>`
                  : ""
              }
            </div>
            <div class="peer-card-bottom">
              <span class="status-text ${p.connected ? "online" : "offline"}">
                ${escapeHtml(p.connected ? this._t("connected") : this._t("disconnected"))}
              </span>
              <span class="peer-counts">
                ↑ ${escapeHtml(this._t("sharedOutCount", { n: (p.exports || []).length }))}
                ·
                ↓ ${escapeHtml(this._t("receivedCount", { n: importedCount }))}
              </span>
            </div>
          </button>
        `;
      })
      .join("");
    return `<section class="peer-strip">${cards}</section>`;
  }

  _renderPeerWorkspace(peer) {
    const isYaml = peer.managed_by === "yaml";
    const hasUiOverrides = Boolean(peer.has_ui_overrides);
    const exportedCount = (peer.exports || []).length;
    const offeredCount = (peer.remote_offered || []).length;
    const importedCount = (peer.remote_offered || []).filter((r) => r.imported).length;

    return `
      <section class="workspace">
        ${
          isYaml
            ? `<div class="alert ${hasUiOverrides ? "alert-warn" : "alert-info"}">
                <ha-icon icon="${hasUiOverrides ? "mdi:tune-variant" : "mdi:file-code-outline"}"></ha-icon>
                <span>${escapeHtml(this._t(hasUiOverrides ? "yamlOverrideBanner" : "yamlBanner"))}</span>
                ${
                  hasUiOverrides
                    ? `<button class="btn btn-secondary btn-sm alert-action" data-action="reset-yaml-overrides" ${this._busy ? "disabled" : ""}>
                        <ha-icon icon="mdi:restore"></ha-icon>
                        <span>${escapeHtml(this._t("resetYamlOverrides"))}</span>
                      </button>`
                    : ""
                }
              </div>`
            : ""
        }
        ${
          !peer.connected && peer.last_error
            ? `<div class="alert alert-warn">
                <ha-icon icon="mdi:lan-disconnect"></ha-icon>
                <span><strong>${escapeHtml(this._t("lastErrorLabel"))}:</strong> ${escapeHtml(peer.last_error)}</span>
              </div>`
            : ""
        }
        ${
          peer.rejected_loop_entities && peer.rejected_loop_entities.length
            ? `<div class="alert alert-warn">
                <ha-icon icon="mdi:shield-alert-outline"></ha-icon>
                <span>${escapeHtml(this._t("loopWarning", { entities: peer.rejected_loop_entities.join(", ") }))}</span>
              </div>`
            : ""
        }

        <div class="tabs">
          <button class="tab ${this._activeTab === "exports" ? "active" : ""}" data-tab="exports">
            <ha-icon icon="mdi:export-variant"></ha-icon>
            <span>${escapeHtml(this._t("tabExports"))}</span>
            <span class="tab-badge">${exportedCount}</span>
          </button>
          <button class="tab ${this._activeTab === "imports" ? "active" : ""}" data-tab="imports">
            <ha-icon icon="mdi:import"></ha-icon>
            <span>${escapeHtml(this._t("tabImports"))}</span>
            <span class="tab-badge">${importedCount}/${offeredCount}</span>
          </button>
          <button class="tab ${this._activeTab === "connection" ? "active" : ""}" data-tab="connection">
            <ha-icon icon="mdi:cog-outline"></ha-icon>
            <span>${escapeHtml(this._t("tabConnection"))}</span>
          </button>
        </div>

        <div class="tab-body">
          ${
            this._activeTab === "exports"
              ? this._renderExportsTab(peer)
              : this._activeTab === "imports"
                ? this._renderImportsTab(peer)
                : this._renderConnectionTab(peer, isYaml)
          }
        </div>
      </section>
    `;
  }

  _renderExportsTab(peer) {
    const q = this._exportsSearch.trim().toLowerCase();
    const exports = (peer.exports || []).filter((ex) => {
      if (!q) return true;
      return (
        ex.entity_id.toLowerCase().includes(q) ||
        (ex.name || "").toLowerCase().includes(q) ||
        ex.mode.toLowerCase().includes(q)
      );
    });

    const rows = exports
      .map((ex) => {
        const modeClass =
          ex.mode === "read_write"
            ? "mode-rw"
            : ex.mode === "execute"
              ? "mode-exec"
              : "mode-ro";
        const details = [];
        if (ex.attributes && ex.attributes.length) {
          details.push(
            `<span class="meta-chip"><strong>${escapeHtml(this._t("attributesLabel"))}:</strong> ${escapeHtml(ex.attributes.join(", "))}</span>`
          );
        }
        if (ex.mode === "read_write" && ex.allowed_services) {
          const svcParts = Object.entries(ex.allowed_services).map(([svc, keys]) => {
            const label = this._tMap("services", svc);
            return keys && keys.length ? `${label} (${keys.join(", ")})` : label;
          });
          if (svcParts.length) {
            details.push(
              `<span class="meta-chip"><strong>${escapeHtml(this._t("servicesLabel"))}:</strong> ${escapeHtml(svcParts.join(" · "))}</span>`
            );
          }
        }
        if (ex.bounds && Object.keys(ex.bounds).length) {
          const boundParts = Object.entries(ex.bounds).map(([param, b]) => {
            const lo = b.min !== undefined ? b.min : "−∞";
            const hi = b.max !== undefined ? b.max : "+∞";
            return `${this._tMap("params", param)}: ${lo}–${hi}`;
          });
          details.push(
            `<span class="meta-chip meta-chip-warn"><strong>${escapeHtml(this._t("boundsLabel"))}:</strong> ${escapeHtml(boundParts.join(", "))}</span>`
          );
        }
        if (ex.mode === "execute" && ex.source_domain === "automation") {
          const safe = ex.enforce_skip_condition_false !== false;
          details.push(
            `<span class="meta-chip ${safe ? "meta-chip-ok" : "meta-chip-warn"}">
              ${escapeHtml(safe ? this._t("conditionsEnforced") : this._t("conditionsBypassAllowed"))}
            </span>`
          );
        }

        return `
          <div class="entity-row">
            <div class="entity-main">
              <div class="entity-icon-wrap">
                <ha-icon icon="${escapeHtml(domainIcon(ex.source_domain, ex.icon))}"></ha-icon>
              </div>
              <div class="entity-info">
                <div class="entity-title-line">
                  <span class="entity-name">${escapeHtml(ex.name)}</span>
                  <span class="pill ${modeClass}">${escapeHtml(this._modeLabel(ex.mode))}</span>
                  <span class="arrow-hint">${escapeHtml(this._t("targetPlatform"))}: <code>${escapeHtml(ex.target_platform)}</code></span>
                </div>
                <div class="entity-sub-line">
                  <code>${escapeHtml(ex.entity_id)}</code>
                  ${
                    ex.exists
                      ? `<span class="state-chip">${escapeHtml(ex.state)}</span>`
                      : `<span class="state-chip state-warn">${escapeHtml(this._t("missingEntity"))}</span>`
                  }
                </div>
                ${details.length ? `<div class="meta-chips">${details.join("")}</div>` : ""}
              </div>
            </div>
            <div class="entity-actions">
              <button class="btn btn-secondary btn-sm" data-edit-export="${escapeHtml(ex.entity_id)}" ${this._busy ? "disabled" : ""}>
                <ha-icon icon="mdi:pencil-outline"></ha-icon>
                <span>${escapeHtml(this._t("edit"))}</span>
              </button>
              <button class="btn btn-danger-ghost btn-sm" data-remove-export="${escapeHtml(ex.entity_id)}" title="${escapeHtml(this._t("remove"))}" ${this._busy ? "disabled" : ""}>
                <ha-icon icon="mdi:delete-outline"></ha-icon>
              </button>
            </div>
          </div>
        `;
      })
      .join("");

    return `
      <div class="section-header">
        <p class="section-desc">${escapeHtml(this._t("exportsIntro"))}</p>
        <div class="section-controls">
          ${
            (peer.exports || []).length > 3
              ? `<input class="input search-input" type="search" data-bind="exportsSearch" value="${escapeHtml(this._exportsSearch)}" placeholder="${escapeHtml(this._t("searchExports"))}">`
              : ""
          }
          <button class="btn btn-primary" data-action="open-add-export" ${this._busy ? "disabled" : ""}>
            <ha-icon icon="mdi:plus"></ha-icon>
            <span>${escapeHtml(this._t("addExport"))}</span>
          </button>
        </div>
      </div>

      ${
        (peer.exports || []).length === 0
          ? `<div class="empty-inline">
              <ha-icon icon="mdi:share-variant-outline" class="empty-inline-icon"></ha-icon>
              <h3>${escapeHtml(this._t("noExportsTitle"))}</h3>
              <p>${escapeHtml(this._t("noExportsDesc"))}</p>
              <button class="btn btn-primary" data-action="open-add-export">
                <ha-icon icon="mdi:plus"></ha-icon>
                <span>${escapeHtml(this._t("addExport"))}</span>
              </button>
            </div>`
          : `<div class="entity-list">${rows}</div>`
      }
    `;
  }

  _renderImportsTab(peer) {
    const offered = peer.remote_offered || [];
    const importedCount = offered.filter((o) => o.imported).length;
    const q = this._offeredSearch.trim().toLowerCase();
    const filteredOffered = offered.filter((item) => {
      if (!q) return true;
      return (
        item.entity_id.toLowerCase().includes(q) ||
        (item.name || "").toLowerCase().includes(q) ||
        item.target_platform.toLowerCase().includes(q)
      );
    });

    const draft = this._importDraft || {
      include: ["*"],
      exclude: [],
      allowed_modes: ["read_only", "read_write", "execute"],
    };

    const offeredHtml =
      offered.length === 0
        ? `<div class="empty-inline">
            <ha-icon icon="${peer.connected ? "mdi:inbox-outline" : "mdi:lan-disconnect"}" class="empty-inline-icon"></ha-icon>
            <p>${escapeHtml(peer.connected ? this._t("noOfferedConnected") : this._t("noOfferedOffline"))}</p>
          </div>`
        : `<div class="entity-list">
            ${filteredOffered
              .map((item) => {
                const modeClass =
                  item.mode === "read_write"
                    ? "mode-rw"
                    : item.mode === "execute"
                      ? "mode-exec"
                      : "mode-ro";
                return `
                  <div class="entity-row ${item.imported ? "" : "entity-row-muted"}">
                    <div class="entity-main">
                      <label class="switch" title="${escapeHtml(item.imported ? this._t("importedBadge") : this._t("ignoredBadge"))}">
                        <input type="checkbox" data-toggle-offered="${escapeHtml(item.entity_id)}" ${item.imported ? "checked" : ""} ${this._busy ? "disabled" : ""}>
                        <span class="slider"></span>
                      </label>
                      <div class="entity-icon-wrap">
                        <ha-icon icon="${escapeHtml(domainIcon(item.target_platform, item.icon))}"></ha-icon>
                      </div>
                      <div class="entity-info">
                        <div class="entity-title-line">
                          <span class="entity-name">${escapeHtml(item.name)}</span>
                          <span class="pill ${modeClass}">${escapeHtml(this._modeLabel(item.mode))}</span>
                          <span class="arrow-hint">→ <code>${escapeHtml(item.target_platform)}</code></span>
                        </div>
                        <div class="entity-sub-line">
                          <code>${escapeHtml(item.entity_id)}</code>
                          ${
                            item.imported && item.state !== null && item.state !== undefined
                              ? `<span class="state-chip">${escapeHtml(item.state)}${item.unit_of_measurement ? ` ${escapeHtml(item.unit_of_measurement)}` : ""}</span>`
                              : `<span class="state-chip ${item.imported ? "" : "state-muted"}">${escapeHtml(item.imported ? this._t("importedBadge") : this._t("ignoredBadge"))}</span>`
                          }
                        </div>
                      </div>
                    </div>
                    ${
                      item.imported && item.local_entity_id
                        ? `<div class="entity-actions">
                            <button class="btn btn-secondary btn-sm" data-open-entity="${escapeHtml(item.local_entity_id)}">
                              <ha-icon icon="mdi:open-in-new"></ha-icon>
                              <span>${escapeHtml(this._t("openEntity"))}</span>
                            </button>
                          </div>`
                        : ""
                    }
                  </div>
                `;
              })
              .join("")}
          </div>`;

    const includeChips = (draft.include || [])
      .map(
        (pat) => `
          <span class="pattern-chip">
            <code>${escapeHtml(pat)}</code>
            <button data-remove-include="${escapeHtml(pat)}">×</button>
          </span>
        `
      )
      .join("");

    const excludeChips = (draft.exclude || [])
      .map(
        (pat) => `
          <span class="pattern-chip pattern-chip-exclude">
            <code>${escapeHtml(pat)}</code>
            <button data-remove-exclude="${escapeHtml(pat)}">×</button>
          </span>
        `
      )
      .join("");

    return `
      <p class="section-desc">${escapeHtml(this._t("importsIntro"))}</p>

      <div class="card">
        <div class="card-header-row">
          <div>
            <h3>${escapeHtml(this._t("offeredHeading"))}</h3>
            ${
              offered.length > 0
                ? `<span class="muted">${escapeHtml(this._t("offeredSummary", { imported: importedCount, total: offered.length }))}</span>`
                : ""
            }
          </div>
          ${
            offered.length > 3
              ? `<input class="input search-input" type="search" data-bind="offeredSearch" value="${escapeHtml(this._offeredSearch)}" placeholder="${escapeHtml(this._t("searchOffered"))}">`
              : ""
          }
        </div>
        ${offeredHtml}
      </div>

      <div class="card">
        <div class="card-header-row">
          <h3>${escapeHtml(this._t("filtersHeading"))}</h3>
          <div class="preset-row">
            <button class="btn btn-secondary btn-sm" data-import-preset="all" ${this._busy ? "disabled" : ""}>${escapeHtml(this._t("presetAll"))}</button>
            <button class="btn btn-secondary btn-sm" data-import-preset="ro" ${this._busy ? "disabled" : ""}>${escapeHtml(this._t("presetReadOnly"))}</button>
            <button class="btn btn-secondary btn-sm" data-import-preset="none" ${this._busy ? "disabled" : ""}>${escapeHtml(this._t("presetNone"))}</button>
          </div>
        </div>

        <div class="form-group">
          <label class="field-label">${escapeHtml(this._t("allowedModesLabel"))}</label>
          <div class="checkbox-row">
            ${["read_only", "read_write", "execute"]
              .map(
                (m) => `
                  <label class="check-pill">
                    <input type="checkbox" data-import-mode="${m}" ${(draft.allowed_modes || []).includes(m) ? "checked" : ""} ${this._busy ? "disabled" : ""}>
                    <span>${escapeHtml(this._modeLabel(m))}</span>
                  </label>
                `
              )
              .join("")}
          </div>
        </div>

        <div class="two-col">
          <div class="form-group">
            <label class="field-label">${escapeHtml(this._t("includeLabel"))}</label>
            <div class="chip-box">${includeChips || `<span class="muted">—</span>`}</div>
            <div class="inline-add">
              <input class="input" type="text" id="add-include-input" placeholder="${escapeHtml(this._t("addPatternPlaceholder"))}">
              <button class="btn btn-secondary btn-sm" data-action="add-include">${escapeHtml(this._t("addBtn"))}</button>
            </div>
          </div>
          <div class="form-group">
            <label class="field-label">${escapeHtml(this._t("excludeLabel"))}</label>
            <div class="chip-box">${excludeChips || `<span class="muted">—</span>`}</div>
            <div class="inline-add">
              <input class="input" type="text" id="add-exclude-input" placeholder="${escapeHtml(this._t("addPatternPlaceholder"))}">
              <button class="btn btn-secondary btn-sm" data-action="add-exclude">${escapeHtml(this._t("addBtn"))}</button>
            </div>
          </div>
        </div>

        <div class="card-footer">
          <button class="btn btn-primary" data-action="save-imports" ${this._busy ? "disabled" : ""}>
            <ha-icon icon="mdi:content-save-outline"></ha-icon>
            <span>${escapeHtml(this._t("saveFilters"))}</span>
          </button>
        </div>
      </div>
    `;
  }

  _renderConnectionTab(peer, isYaml) {
    const d = this._connDraft || {
      role: peer.role,
      url: peer.url || "",
      client_id: "",
      entity_prefix: peer.entity_prefix || "",
      allow_insecure_ws: peer.allow_insecure_ws,
      allowed_networks: (peer.allowed_networks || []).join(", "),
      secret: "",
    };
    const { localUrl, externalUrl } = this._defaultServerUrls();
    const previewPrefix = d.entity_prefix.trim()
      ? `${d.entity_prefix.trim()} Living Room Temp`
      : "Living Room Temp";

    return `
      ${
        peer.role === "server"
          ? `<div class="card card-accent">
              <div class="card-header-row">
                <h3>${escapeHtml(this._t("pairingInfoTitle"))}</h3>
                ${
                  peer.allowed_networks && peer.allowed_networks.length
                    ? `<span class="pill mode-rw">🔒 ${escapeHtml(this._t("lanProtectedBadge"))}</span>`
                    : ""
                }
              </div>
              <div class="pairing-grid">
                <div class="pairing-item">
                  <span class="field-label">${escapeHtml(this._t("pairingLocalUrlLabel"))}</span>
                  <div class="copy-row">
                    <code>${escapeHtml(localUrl)}</code>
                    <button class="btn btn-secondary btn-sm" data-copy="${escapeHtml(localUrl)}">${escapeHtml(this._t("copy"))}</button>
                  </div>
                  <span class="field-hint">${escapeHtml(this._t("pairingLocalHint"))}</span>
                </div>
                ${
                  externalUrl
                    ? `<div class="pairing-item">
                        <span class="field-label">${escapeHtml(this._t("pairingUrlLabel"))}</span>
                        <div class="copy-row">
                          <code>${escapeHtml(externalUrl)}</code>
                          <button class="btn btn-secondary btn-sm" data-copy="${escapeHtml(externalUrl)}">${escapeHtml(this._t("copy"))}</button>
                        </div>
                      </div>`
                    : ""
                }
                <div class="pairing-item">
                  <span class="field-label">${escapeHtml(this._t("pairingIdLabel"))}</span>
                  <div class="copy-row">
                    <code>${escapeHtml(peer.peer_id)}</code>
                    <button class="btn btn-secondary btn-sm" data-copy="${escapeHtml(peer.peer_id)}">${escapeHtml(this._t("copy"))}</button>
                  </div>
                </div>
              </div>
            </div>`
          : ""
      }

      <div class="card">
        <h3>${escapeHtml(this._t("connectionHeading"))}</h3>
        <div class="two-col">
          <div class="form-group">
            <label class="field-label">${escapeHtml(this._t("roleLabel"))}</label>
            <select class="input" data-conn-field="role">
              <option value="server" ${d.role === "server" ? "selected" : ""}>${escapeHtml(this._t("roleServer"))}</option>
              <option value="client" ${d.role === "client" ? "selected" : ""}>${escapeHtml(this._t("roleClient"))}</option>
            </select>
          </div>
          <div class="form-group">
            <label class="field-label">${escapeHtml(this._t("entityPrefixLabel"))}</label>
            <input class="input" type="text" data-conn-field="entity_prefix" value="${escapeHtml(d.entity_prefix)}">
            <span class="field-hint">${escapeHtml(this._t("entityPrefixHelp"))}<code id="prefix-preview">${escapeHtml(previewPrefix)}</code></span>
          </div>
        </div>

        ${
          d.role === "client"
            ? `<div class="two-col">
                <div class="form-group">
                  <label class="field-label">${escapeHtml(this._t("urlLabel"))}</label>
                  <input class="input" type="url" data-conn-field="url" value="${escapeHtml(d.url)}" placeholder="${escapeHtml(this._t("urlPlaceholder"))}">
                </div>
                <div class="form-group">
                  <label class="field-label">${escapeHtml(this._t("clientIdLabel"))}</label>
                  <input class="input" type="text" data-conn-field="client_id" value="${escapeHtml(d.client_id)}" placeholder="${escapeHtml(peer.peer_id)}">
                  <span class="field-hint">${escapeHtml(this._t("clientIdHelp"))}</span>
                </div>
              </div>`
            : `<div class="form-group">
                <div class="card-header-row" style="margin-bottom:6px;">
                  <label class="field-label" style="margin:0;">${escapeHtml(this._t("allowedNetworksLabel"))}</label>
                  <div class="preset-row">
                    <button class="btn btn-secondary btn-sm" data-action="conn-preset-lan">${escapeHtml(this._t("presetLanOnly"))}</button>
                    <button class="btn btn-secondary btn-sm" data-action="conn-preset-any">${escapeHtml(this._t("presetAnyNet"))}</button>
                  </div>
                </div>
                <input class="input" type="text" data-conn-field="allowed_networks" value="${escapeHtml(d.allowed_networks)}" placeholder="192.168.0.0/24, 192.168.50.0/24">
                <span class="field-hint">${escapeHtml(this._t("allowedNetworksHelp"))}</span>
              </div>`
        }

        <div class="form-group">
          <label class="field-label">${escapeHtml(this._t("secretRotateLabel"))}</label>
          <div class="inline-add">
            <input class="input" type="password" data-conn-field="secret" value="${escapeHtml(d.secret)}" autocomplete="new-password">
            <button class="btn btn-secondary btn-sm" data-action="gen-conn-secret">${escapeHtml(this._t("generateSecret"))}</button>
            ${
              d.secret
                ? `<button class="btn btn-secondary btn-sm" data-action="copy-conn-secret">${escapeHtml(this._t("copy"))}</button>
                   ${
                     d.role === "server"
                       ? `<button class="btn btn-secondary btn-sm" data-action="copy-conn-pairing">${escapeHtml(this._t("copyPairingCode"))}</button>`
                       : ""
                   }`
                : ""
            }
          </div>
          <span class="field-hint">${escapeHtml(this._t("secretHelp"))}</span>
        </div>

        <label class="checkbox-line">
          <input type="checkbox" data-conn-check="allow_insecure_ws" ${d.allow_insecure_ws ? "checked" : ""}>
          <span>${escapeHtml(this._t("allowInsecureLabel"))}</span>
        </label>

        <div class="card-footer">
          <button class="btn btn-primary" data-action="save-connection" ${this._busy ? "disabled" : ""}>
            <ha-icon icon="mdi:content-save-outline"></ha-icon>
            <span>${escapeHtml(this._t("saveConnection"))}</span>
          </button>
        </div>
      </div>

      <div class="card">
        <div class="card-header-row">
          <div>
            <h3>${escapeHtml(this._t("yamlHeading"))}</h3>
            <p class="section-desc">${escapeHtml(this._t("yamlDesc"))}</p>
          </div>
          <button class="btn btn-secondary btn-sm" data-copy="${escapeHtml(peer.yaml_snippet)}">
            <ha-icon icon="mdi:content-copy"></ha-icon>
            <span>${escapeHtml(this._t("copyYaml"))}</span>
          </button>
        </div>
        <pre class="yaml-pre"><code>${escapeHtml(peer.yaml_snippet)}</code></pre>
      </div>

      ${
        !isYaml
          ? `<div class="card card-danger">
              <div class="card-header-row">
                <div>
                  <h3>${escapeHtml(this._t("dangerZoneTitle"))}</h3>
                  <p class="section-desc">${escapeHtml(this._t("dangerZoneDesc"))}</p>
                </div>
                <button class="btn btn-danger" data-action="open-delete-peer" ${this._busy ? "disabled" : ""}>
                  <ha-icon icon="mdi:delete-outline"></ha-icon>
                  <span>${escapeHtml(this._t("deletePeer"))}</span>
                </button>
              </div>
            </div>`
          : ""
      }
    `;
  }

  _renderModal() {
    const m = this._modal;
    if (!m) return "";
    if (m.type === "addPeer") return this._renderAddPeerModal(m);
    if (m.type === "pairingReady") return this._renderPairingReadyModal(m);
    if (m.type === "deletePeer") return this._renderDeletePeerModal(m);
    if (m.type === "export") return this._renderExportModal(m);
    return "";
  }

  _renderPairingReadyModal(m) {
    const useWs = m.targetUrl.startsWith("ws://");
    const code = encodePairingCode({
      url: m.targetUrl,
      client_id: m.peer_id,
      secret: m.secret,
      allow_insecure_ws: useWs,
    });
    return `
      <div class="modal-backdrop" data-action="close-modal">
        <div class="modal" data-stop-prop>
          <div class="modal-header">
            <h2>${escapeHtml(this._t("pairingReadyTitle"))}</h2>
            <button class="btn btn-icon" data-action="close-modal">×</button>
          </div>
          <div class="modal-body">
            <p class="section-desc">${escapeHtml(this._t("pairingReadyDesc"))}</p>

            <div class="form-group">
              <div class="card-header-row" style="margin-bottom:6px;">
                <label class="field-label" style="margin:0;">${escapeHtml(this._t("pairingTargetUrlLabel"))}</label>
                <div class="preset-row">
                  <button class="btn btn-secondary btn-sm" data-action="pairing-use-local">${escapeHtml(this._t("pairingUseLocal"))}</button>
                  ${
                    m.externalUrl
                      ? `<button class="btn btn-secondary btn-sm" data-action="pairing-use-external">${escapeHtml(this._t("pairingUseExternal"))}</button>`
                      : ""
                  }
                </div>
              </div>
              <input class="input" type="url" data-pairing-url value="${escapeHtml(m.targetUrl)}">
            </div>

            <div class="form-group">
              <pre class="yaml-pre" style="word-break:break-all;white-space:pre-wrap;"><code id="pairing-code-box">${escapeHtml(code)}</code></pre>
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-action="close-modal">${escapeHtml(this._t("done"))}</button>
            <button class="btn btn-primary" data-action="copy-modal-pairing">
              <ha-icon icon="mdi:content-copy"></ha-icon>
              <span>${escapeHtml(this._t("copyPairingCode"))}</span>
            </button>
          </div>
        </div>
      </div>
    `;
  }

  _renderAddPeerModal(m) {
    const parsedPairing =
      m.role === "client" && m.pairing_code.trim()
        ? decodePairingCodeClient(m.pairing_code)
        : null;
    const pairingInvalid =
      m.role === "client" && m.pairing_code.trim() && !parsedPairing;

    return `
      <div class="modal-backdrop" data-action="close-modal">
        <div class="modal" data-stop-prop>
          <div class="modal-header">
            <h2>${escapeHtml(this._t("modalAddPeerTitle"))}</h2>
            <button class="btn btn-icon" data-action="close-modal">×</button>
          </div>
          <div class="modal-body">
            ${m.error ? `<div class="alert alert-error">${escapeHtml(m.error)}</div>` : ""}

            <div class="role-cards">
              <button class="role-card ${m.role === "server" ? "active" : ""}" data-addpeer-role="server">
                <ha-icon icon="mdi:server-network"></ha-icon>
                <strong>${escapeHtml(this._t("roleServer"))}</strong>
                <span>${escapeHtml(this._t("roleServerHelp"))}</span>
              </button>
              <button class="role-card ${m.role === "client" ? "active" : ""}" data-addpeer-role="client">
                <ha-icon icon="mdi:lan-connect"></ha-icon>
                <strong>${escapeHtml(this._t("roleClient"))}</strong>
                <span>${escapeHtml(this._t("roleClientHelp"))}</span>
              </button>
            </div>

            ${
              m.role === "server"
                ? `<div class="role-cards">
                    <button class="role-card ${m.netMode === "lan" ? "active" : ""}" data-addpeer-netmode="lan">
                      <ha-icon icon="mdi:home-lock"></ha-icon>
                      <strong>${escapeHtml(this._t("netModeLan"))}</strong>
                      <span>${escapeHtml(this._t("netModeLanDesc"))}</span>
                    </button>
                    <button class="role-card ${m.netMode === "wss" ? "active" : ""}" data-addpeer-netmode="wss">
                      <ha-icon icon="mdi:web-check"></ha-icon>
                      <strong>${escapeHtml(this._t("netModeWss"))}</strong>
                      <span>${escapeHtml(this._t("netModeWssDesc"))}</span>
                    </button>
                  </div>`
                : `<div class="form-group">
                    <label class="field-label">${escapeHtml(this._t("pairingCodeLabel"))}</label>
                    <input class="input" type="text" data-addpeer-pairing value="${escapeHtml(m.pairing_code)}" placeholder="${escapeHtml(this._t("pairingCodePlaceholder"))}">
                    ${
                      parsedPairing
                        ? `<div class="alert alert-info" style="margin:8px 0 0;padding:8px 12px;">
                            <ha-icon icon="mdi:check-circle-outline"></ha-icon>
                            <span>${escapeHtml(this._t("pairingCodeValid"))}: <code>${escapeHtml(parsedPairing.url)}</code> · ID: <code>${escapeHtml(parsedPairing.client_id)}</code></span>
                          </div>`
                        : pairingInvalid
                          ? `<span class="field-hint" style="color:var(--error-color,#db4437);">${escapeHtml(this._t("pairingCodeInvalid"))}</span>`
                          : ""
                    }
                  </div>`
            }

            <div class="two-col">
              <div class="form-group">
                <label class="field-label">${escapeHtml(this._t("peerIdLabel"))} *</label>
                <input class="input" type="text" data-addpeer-field="peer_id" value="${escapeHtml(m.peer_id)}" placeholder="cabin">
                <span class="field-hint">${escapeHtml(this._t("peerIdHelp"))}</span>
              </div>
              <div class="form-group">
                <label class="field-label">${escapeHtml(this._t("entityPrefixLabel"))}</label>
                <input class="input" type="text" data-addpeer-field="entity_prefix" value="${escapeHtml(m.entity_prefix)}" placeholder="${escapeHtml(m.peer_id || "cabin")}">
              </div>
            </div>

            ${
              !parsedPairing
                ? `<div class="form-group">
                    <label class="field-label">${escapeHtml(this._t("secretLabel"))} *</label>
                    <div class="inline-add">
                      <input class="input" type="text" data-addpeer-field="secret" value="${escapeHtml(m.secret)}">
                      <button class="btn btn-secondary btn-sm" data-action="gen-addpeer-secret">${escapeHtml(this._t("generateSecret"))}</button>
                      <button class="btn btn-secondary btn-sm" data-action="copy-addpeer-secret">${escapeHtml(this._t("copy"))}</button>
                    </div>
                    <span class="field-hint">${escapeHtml(this._t("secretHelp"))}</span>
                  </div>`
                : ""
            }

            ${
              m.role === "client" && !parsedPairing
                ? `<div class="two-col">
                    <div class="form-group">
                      <label class="field-label">${escapeHtml(this._t("urlLabel"))} *</label>
                      <input class="input" type="url" data-addpeer-field="url" value="${escapeHtml(m.url)}" placeholder="ws://192.168.50.151:8123/api/peer_link/ws">
                    </div>
                    <div class="form-group">
                      <label class="field-label">${escapeHtml(this._t("clientIdLabel"))}</label>
                      <input class="input" type="text" data-addpeer-field="client_id" value="${escapeHtml(m.client_id)}" placeholder="${escapeHtml(m.peer_id || "")}">
                      <span class="field-hint">${escapeHtml(this._t("clientIdHelp"))}</span>
                    </div>
                  </div>`
                : ""
            }

            ${
              m.role === "server"
                ? `<div class="form-group">
                    <label class="field-label">${escapeHtml(this._t("allowedNetworksLabel"))}</label>
                    <input class="input" type="text" data-addpeer-field="allowed_networks" value="${escapeHtml(m.allowed_networks)}" placeholder="192.168.0.0/24">
                    <span class="field-hint">${escapeHtml(this._t("allowedNetworksHelp"))}</span>
                  </div>`
                : ""
            }

            ${
              !parsedPairing
                ? `<label class="checkbox-line">
                    <input type="checkbox" data-addpeer-check="allow_insecure_ws" ${m.allow_insecure_ws ? "checked" : ""}>
                    <span>${escapeHtml(this._t("allowInsecureLabel"))}</span>
                  </label>`
                : ""
            }
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-action="close-modal">${escapeHtml(this._t("cancel"))}</button>
            <button class="btn btn-primary" data-action="submit-add-peer" ${this._busy ? "disabled" : ""}>${escapeHtml(this._t("create"))}</button>
          </div>
        </div>
      </div>
    `;
  }

  _renderDeletePeerModal(m) {
    return `
      <div class="modal-backdrop" data-action="close-modal">
        <div class="modal modal-sm" data-stop-prop>
          <div class="modal-header">
            <h2>${escapeHtml(this._t("confirmDeleteTitle", { peer: m.peer_id }))}</h2>
            <button class="btn btn-icon" data-action="close-modal">×</button>
          </div>
          <div class="modal-body">
            <p>${escapeHtml(this._t("confirmDeleteBody"))}</p>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-action="close-modal">${escapeHtml(this._t("cancel"))}</button>
            <button class="btn btn-danger" data-action="confirm-delete-peer" ${this._busy ? "disabled" : ""}>${escapeHtml(this._t("delete"))}</button>
          </div>
        </div>
      </div>
    `;
  }

  _renderExportModal(m) {
    const peer = this._selectedPeer();
    const exportedIds = new Set((peer && peer.exports ? peer.exports : []).map((e) => e.entity_id));
    const entities = this._localEntities || [];
    const selectedEntity = entities.find((e) => e.entity_id === m.entity_id) || null;
    const supportedModes = selectedEntity
      ? selectedEntity.supported_modes
      : [
          "read_only",
          ...(this._meta.rw_domains.includes(m.domain) ? ["read_write"] : []),
          ...(this._meta.execute_domains.includes(m.domain) ? ["execute"] : []),
        ];

    const q = m.search.trim().toLowerCase();
    const filteredEntities = entities
      .filter((e) => {
        if (m.domainFilter !== "all" && e.domain !== m.domainFilter) return false;
        if (!q) return true;
        return (
          e.entity_id.toLowerCase().includes(q) ||
          e.name.toLowerCase().includes(q) ||
          (e.area_name || "").toLowerCase().includes(q)
        );
      })
      .slice(0, 120);

    const pickerSection = m.isEdit
      ? `<div class="selected-entity-banner">
          <ha-icon icon="${escapeHtml(domainIcon(m.domain, selectedEntity && selectedEntity.icon))}"></ha-icon>
          <div>
            <strong>${escapeHtml((selectedEntity && selectedEntity.name) || m.entity_id)}</strong>
            <code>${escapeHtml(m.entity_id)}</code>
          </div>
        </div>`
      : `<div class="modal-step">
          <h3>${escapeHtml(this._t("stepPickEntity"))}</h3>
          <input class="input" type="search" id="entity-search-input" value="${escapeHtml(m.search)}" placeholder="${escapeHtml(this._t("searchEntities"))}">
          <div class="domain-pills">
            ${FILTER_DOMAINS.map(
              (dom) => `
                <button class="domain-pill ${m.domainFilter === dom ? "active" : ""}" data-domain-filter="${dom}">
                  ${escapeHtml(dom === "all" ? this._t("domainAll") : this._tMap("domains", dom))}
                </button>
              `
            ).join("")}
          </div>
          <div class="entity-picker-list">
            ${
              filteredEntities.length === 0
                ? `<div class="muted pad">${escapeHtml(this._t("noEntitiesMatch"))}</div>`
                : filteredEntities
                    .map(
                      (e) => `
                        <button class="picker-item ${m.entity_id === e.entity_id ? "selected" : ""}" data-pick-entity="${escapeHtml(e.entity_id)}">
                          <ha-icon icon="${escapeHtml(domainIcon(e.domain, e.icon))}"></ha-icon>
                          <div class="picker-item-text">
                            <span class="picker-name">${escapeHtml(e.name)}</span>
                            <span class="picker-sub">
                              <code>${escapeHtml(e.entity_id)}</code>
                              ${e.area_name ? ` · ${escapeHtml(e.area_name)}` : ""}
                            </span>
                          </div>
                          <div class="picker-right">
                            <span class="state-chip">${escapeHtml(e.state)}</span>
                            ${exportedIds.has(e.entity_id) ? `<span class="pill pill-muted">${escapeHtml(this._t("alreadyShared"))}</span>` : ""}
                          </div>
                        </button>
                      `
                    )
                    .join("")
            }
          </div>
        </div>`;

    const modeSection = m.entity_id
      ? `<div class="modal-step">
          <h3>${escapeHtml(this._t("stepChooseMode"))}</h3>
          <div class="mode-cards">
            ${["read_only", "read_write", "execute"]
              .map((mode) => {
                const enabled = supportedModes.includes(mode);
                const active = m.mode === mode;
                const desc =
                  !enabled && mode === "read_write"
                    ? this._t("modeUnsupportedRw")
                    : !enabled && mode === "execute"
                      ? this._t("modeUnsupportedExec")
                      : mode === "read_only"
                        ? this._t("modeReadOnlyDesc")
                        : mode === "read_write"
                          ? this._t("modeReadWriteDesc")
                          : this._t("modeExecuteDesc");
                return `
                  <button class="mode-card ${active ? "active" : ""} ${enabled ? "" : "disabled"}" data-pick-mode="${mode}" ${enabled ? "" : "disabled"}>
                    <strong>${escapeHtml(this._modeLabel(mode))}</strong>
                    <span>${escapeHtml(desc)}</span>
                  </button>
                `;
              })
              .join("")}
          </div>
        </div>`
      : "";

    const permissionsSection = m.entity_id
      ? this._renderExportPermissionsSection(m, selectedEntity)
      : "";

    return `
      <div class="modal-backdrop" data-action="close-modal">
        <div class="modal modal-lg" data-stop-prop>
          <div class="modal-header">
            <h2>${escapeHtml(m.isEdit ? this._t("modalEditExportTitle") : this._t("modalAddExportTitle"))}</h2>
            <button class="btn btn-icon" data-action="close-modal">×</button>
          </div>
          <div class="modal-body">
            ${m.error ? `<div class="alert alert-error">${escapeHtml(m.error)}</div>` : ""}
            ${pickerSection}
            ${modeSection}
            ${permissionsSection}
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" data-action="close-modal">${escapeHtml(this._t("cancel"))}</button>
            <button class="btn btn-primary" data-action="submit-export" ${!m.entity_id || this._busy ? "disabled" : ""}>${escapeHtml(this._t("save"))}</button>
          </div>
        </div>
      </div>
    `;
  }

  _renderExportPermissionsSection(m, selectedEntity) {
    // Attributes picker
    const liveAttrs = (selectedEntity && selectedEntity.attributes) || [];
    const liveAttrKeys = new Set(liveAttrs.map((a) => a.key));
    const extraSelectedAttrs = Array.from(m.attributes).filter((k) => !liveAttrKeys.has(k));

    const attrPills = [
      ...liveAttrs.map(
        (a) => `
          <label class="check-pill ${a.sensitive ? "check-pill-warn" : ""}">
            <input type="checkbox" data-toggle-attr="${escapeHtml(a.key)}" ${m.attributes.has(a.key) ? "checked" : ""}>
            <span>${escapeHtml(a.key)}</span>
            ${a.sensitive ? `<span class="warn-tag">⚠ ${escapeHtml(this._t("sensitiveWarn"))}</span>` : ""}
          </label>
        `
      ),
      ...extraSelectedAttrs.map(
        (k) => `
          <label class="check-pill">
            <input type="checkbox" data-toggle-attr="${escapeHtml(k)}" checked>
            <span>${escapeHtml(k)}</span>
          </label>
        `
      ),
    ].join("");

    // RW Services & numeric bounds
    let rwHtml = "";
    if (m.mode === "read_write") {
      const catalog = this._meta.domain_service_catalog[m.domain] || {};
      const numericParams = {};
      const serviceRows = Object.entries(catalog)
        .map(([svc, spec]) => {
          const checked = Object.prototype.hasOwnProperty.call(m.services, svc);
          const selectedKeys = m.services[svc] || new Set();
          if (checked && spec.numeric_params) {
            for (const [pk, meta] of Object.entries(spec.numeric_params)) {
              if (selectedKeys.has(pk)) numericParams[pk] = meta;
            }
          }
          const paramChecks = (spec.params || [])
            .map(
              (param) => `
                <label class="check-pill check-pill-sm">
                  <input type="checkbox" data-toggle-svc-param="${escapeHtml(svc)}:${escapeHtml(param)}" ${selectedKeys.has(param) ? "checked" : ""} ${checked ? "" : "disabled"}>
                  <span>${escapeHtml(this._tMap("params", param))}</span>
                </label>
              `
            )
            .join("");

          return `
            <div class="svc-card ${checked ? "active" : ""}">
              <label class="checkbox-line">
                <input type="checkbox" data-toggle-svc="${escapeHtml(svc)}" ${checked ? "checked" : ""}>
                <strong>${escapeHtml(this._tMap("services", svc))}</strong>
                <code class="muted">${escapeHtml(svc)}</code>
              </label>
              ${paramChecks ? `<div class="svc-params">${paramChecks}</div>` : ""}
            </div>
          `;
        })
        .join("");

      const boundRows = Object.entries(numericParams)
        .map(([param, meta]) => {
          const cur = m.bounds[param] || { min: "", max: "" };
          return `
            <div class="bound-row">
              <span class="bound-name">${escapeHtml(this._tMap("params", param))} (<code>${escapeHtml(param)}</code>)</span>
              <label class="bound-field">
                <span>${escapeHtml(this._t("minLabel"))}</span>
                <input class="input input-num" type="number" step="${meta.step || "any"}" data-bound-min="${escapeHtml(param)}" value="${escapeHtml(cur.min)}" placeholder="${meta.min ?? ""}">
              </label>
              <label class="bound-field">
                <span>${escapeHtml(this._t("maxLabel"))}</span>
                <input class="input input-num" type="number" step="${meta.step || "any"}" data-bound-max="${escapeHtml(param)}" value="${escapeHtml(cur.max)}" placeholder="${meta.max ?? ""}">
              </label>
            </div>
          `;
        })
        .join("");

      rwHtml = `
        <div class="sub-section">
          <h4>${escapeHtml(this._t("servicesSectionTitle"))}</h4>
          <p class="field-hint">${escapeHtml(this._t("servicesSectionHelp"))}</p>
          <div class="svc-grid">${serviceRows}</div>
        </div>
        ${
          boundRows
            ? `<div class="sub-section">
                <h4>${escapeHtml(this._t("boundsSectionTitle"))}</h4>
                <div class="bounds-list">${boundRows}</div>
              </div>`
            : ""
        }
      `;
    }

    // Automation execute safety toggle
    let execHtml = "";
    if (m.mode === "execute" && m.domain === "automation") {
      execHtml = `
        <div class="sub-section">
          <h4>${escapeHtml(this._t("automationSafetyTitle"))}</h4>
          <label class="checkbox-line">
            <input type="checkbox" data-toggle-enforce-cond ${m.enforce_conditions ? "checked" : ""}>
            <span>${escapeHtml(this._t("enforceConditionsLabel"))}</span>
          </label>
          <p class="field-hint">${escapeHtml(this._t("enforceConditionsHelp"))}</p>
        </div>
      `;
    }

    return `
      <div class="modal-step">
        <h3>${escapeHtml(this._t("stepPermissions"))}</h3>
        ${rwHtml}
        ${execHtml}
        <div class="sub-section">
          <h4>${escapeHtml(this._t("pickAttributesTitle"))}</h4>
          <p class="field-hint">${escapeHtml(this._t("pickAttributesHelp"))}</p>
          ${attrPills ? `<div class="checkbox-row">${attrPills}</div>` : ""}
          <div class="inline-add" style="margin-top:8px;">
            <input class="input" type="text" id="custom-attr-input" value="${escapeHtml(m.customAttr)}" placeholder="${escapeHtml(this._t("customAttrPlaceholder"))}">
            <button class="btn btn-secondary btn-sm" data-action="add-custom-attr">${escapeHtml(this._t("addBtn"))}</button>
          </div>
        </div>
      </div>
    `;
  }

  // ---- Event Binding ----

  _bindEvents() {
    const root = this.shadowRoot;
    if (!root) return;

    root.querySelectorAll("[data-stop-prop]").forEach((el) => {
      el.addEventListener("click", (e) => e.stopPropagation());
    });

    root.querySelectorAll("[data-action]").forEach((el) => {
      el.addEventListener("click", (e) => {
        const action = el.dataset.action;
        if (action === "close-modal") {
          if (e.target === el || el.tagName === "BUTTON") {
            this._modal = null;
            this._render();
          }
        } else if (action === "refresh") {
          this._loadData();
        } else if (action === "reload-yaml") {
          this._handleReloadYaml();
        } else if (action === "reset-yaml-overrides") {
          this._resetYamlOverrides();
        } else if (action === "clear-error") {
          this._error = "";
          this._render();
        } else if (action === "open-add-peer") {
          this._openAddPeerModal();
        } else if (action === "submit-add-peer") {
          this._submitAddPeer();
        } else if (action === "gen-addpeer-secret" && this._modal) {
          this._modal.secret = generateSecret256();
          this._render();
        } else if (action === "copy-addpeer-secret" && this._modal) {
          this._copyText(this._modal.secret || "");
        } else if (action === "gen-conn-secret" && this._connDraft) {
          this._connDraft.secret = generateSecret256();
          this._render();
        } else if (action === "copy-conn-secret" && this._connDraft) {
          this._copyText(this._connDraft.secret || "");
        } else if (action === "copy-conn-pairing" && this._connDraft) {
          const peer = this._selectedPeer();
          if (peer && this._connDraft.secret) {
            const { localUrl, externalUrl } = this._defaultServerUrls();
            const targetUrl =
              this._connDraft.allow_insecure_ws || !externalUrl ? localUrl : externalUrl;
            const code = encodePairingCode({
              url: targetUrl,
              client_id: peer.peer_id,
              secret: this._connDraft.secret.trim(),
              allow_insecure_ws: targetUrl.startsWith("ws://"),
            });
            this._copyText(code);
          }
        } else if (action === "conn-preset-lan" && this._connDraft) {
          this._connDraft.allowed_networks = (this._meta.private_lan_networks || []).join(", ");
          this._connDraft.allow_insecure_ws = true;
          this._render();
        } else if (action === "conn-preset-any" && this._connDraft) {
          this._connDraft.allowed_networks = "";
          this._render();
        } else if (action === "pairing-use-local" && this._modal && this._modal.type === "pairingReady") {
          this._modal.targetUrl = this._modal.localUrl;
          this._render();
        } else if (action === "pairing-use-external" && this._modal && this._modal.type === "pairingReady") {
          this._modal.targetUrl = this._modal.externalUrl;
          this._render();
        } else if (action === "copy-modal-pairing" && this._modal && this._modal.type === "pairingReady") {
          const code = encodePairingCode({
            url: this._modal.targetUrl,
            client_id: this._modal.peer_id,
            secret: this._modal.secret,
            allow_insecure_ws: this._modal.targetUrl.startsWith("ws://"),
          });
          this._copyText(code);
        } else if (action === "save-connection") {
          this._submitUpdateConnection();
        } else if (action === "open-delete-peer") {
          const peer = this._selectedPeer();
          if (peer) {
            this._modal = {
              type: "deletePeer",
              entry_id: peer.entry_id,
              peer_id: peer.peer_id,
            };
            this._render();
          }
        } else if (action === "confirm-delete-peer") {
          this._confirmDeletePeer();
        } else if (action === "open-add-export") {
          this._openExportModal(null);
        } else if (action === "submit-export") {
          this._submitExportModal();
        } else if (action === "add-custom-attr" && this._modal) {
          const inp = root.getElementById("custom-attr-input");
          const val = inp ? inp.value.trim() : "";
          if (val) {
            this._modal.attributes.add(val);
            this._modal.customAttr = "";
            this._render();
          }
        } else if (action === "add-include" && this._importDraft) {
          const inp = root.getElementById("add-include-input");
          const val = inp ? inp.value.trim() : "";
          if (val && !this._importDraft.include.includes(val)) {
            this._importDraft.include.push(val);
            this._render();
          }
        } else if (action === "add-exclude" && this._importDraft) {
          const inp = root.getElementById("add-exclude-input");
          const val = inp ? inp.value.trim() : "";
          if (val && !this._importDraft.exclude.includes(val)) {
            this._importDraft.exclude.push(val);
            this._render();
          }
        } else if (action === "save-imports") {
          this._saveImportDraft();
        }
      });
    });

    root.querySelectorAll("[data-select-peer]").forEach((el) => {
      el.addEventListener("click", () => {
        this._selectedEntryId = el.dataset.selectPeer;
        this._syncDraftsForSelected({ force: true });
        this._render();
      });
    });

    root.querySelectorAll("[data-tab]").forEach((el) => {
      el.addEventListener("click", () => {
        this._activeTab = el.dataset.tab;
        this._render();
      });
    });

    root.querySelectorAll("[data-copy]").forEach((el) => {
      el.addEventListener("click", () => this._copyText(el.dataset.copy));
    });

    root.querySelectorAll("[data-open-entity]").forEach((el) => {
      el.addEventListener("click", () => this._openMoreInfo(el.dataset.openEntity));
    });

    root.querySelectorAll("[data-edit-export]").forEach((el) => {
      el.addEventListener("click", () => {
        const peer = this._selectedPeer();
        const rule = peer && (peer.exports || []).find((x) => x.entity_id === el.dataset.editExport);
        if (rule) this._openExportModal(rule);
      });
    });

    root.querySelectorAll("[data-remove-export]").forEach((el) => {
      el.addEventListener("click", () => this._removeExport(el.dataset.removeExport));
    });

    root.querySelectorAll("[data-toggle-offered]").forEach((el) => {
      el.addEventListener("change", () => {
        const peer = this._selectedPeer();
        const item =
          peer && (peer.remote_offered || []).find((x) => x.entity_id === el.dataset.toggleOffered);
        if (item) this._toggleOfferedEntity(item);
      });
    });

    root.querySelectorAll("[data-import-preset]").forEach((el) => {
      el.addEventListener("click", () => {
        const preset = el.dataset.importPreset;
        if (preset === "all") {
          this._saveImportDraft({
            include: ["*"],
            exclude: [],
            allowed_modes: ["read_only", "read_write", "execute"],
          });
        } else if (preset === "ro") {
          this._saveImportDraft({
            include: ["*"],
            exclude: [],
            allowed_modes: ["read_only"],
          });
        } else if (preset === "none") {
          this._saveImportDraft({
            include: [],
            exclude: [],
            allowed_modes: ["read_only", "read_write", "execute"],
          });
        }
      });
    });

    root.querySelectorAll("[data-import-mode]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._importDraft) return;
        const mode = el.dataset.importMode;
        const set = new Set(this._importDraft.allowed_modes || []);
        if (el.checked) set.add(mode);
        else set.delete(mode);
        this._importDraft.allowed_modes = Array.from(set);
      });
    });

    root.querySelectorAll("[data-remove-include]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!this._importDraft) return;
        this._importDraft.include = this._importDraft.include.filter(
          (p) => p !== el.dataset.removeInclude
        );
        this._render();
      });
    });

    root.querySelectorAll("[data-remove-exclude]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!this._importDraft) return;
        this._importDraft.exclude = this._importDraft.exclude.filter(
          (p) => p !== el.dataset.removeExclude
        );
        this._render();
      });
    });

    // Search inputs (keep focus smoothly)
    root.querySelectorAll("[data-bind]").forEach((el) => {
      el.addEventListener("input", () => {
        const key = `_${el.dataset.bind}`;
        this[key] = el.value;
        const pos = el.selectionStart;
        this._render();
        const next = this.shadowRoot.querySelector(`[data-bind="${el.dataset.bind}"]`);
        if (next) {
          next.focus();
          if (pos !== null) next.setSelectionRange(pos, pos);
        }
      });
    });

    // Connection form fields
    root.querySelectorAll("[data-conn-field]").forEach((el) => {
      const evt = el.tagName === "SELECT" ? "change" : "input";
      el.addEventListener(evt, () => {
        if (!this._connDraft) return;
        const field = el.dataset.connField;
        this._connDraft[field] = el.value;
        if (field === "role" || field === "secret") {
          this._render();
        } else if (field === "entity_prefix") {
          const prev = root.getElementById("prefix-preview");
          if (prev) {
            const p = el.value.trim();
            prev.textContent = p ? `${p} Living Room Temp` : "Living Room Temp";
          }
        }
      });
    });

    root.querySelectorAll("[data-conn-check]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._connDraft) return;
        this._connDraft[el.dataset.connCheck] = el.checked;
      });
    });

    // Add Peer modal inputs
    root.querySelectorAll("[data-addpeer-role]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!this._modal) return;
        this._modal.role = el.dataset.addpeerRole;
        if (this._modal.role === "client") {
          this._modal.secret = "";
          this._modal.allow_insecure_ws = false;
        } else {
          if (!this._modal.secret) this._modal.secret = generateSecret256();
          this._modal.netMode = this._modal.netMode || "lan";
          this._modal.allow_insecure_ws = this._modal.netMode === "lan";
        }
        this._render();
      });
    });

    root.querySelectorAll("[data-addpeer-netmode]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!this._modal) return;
        this._modal.netMode = el.dataset.addpeerNetmode;
        if (this._modal.netMode === "lan") {
          this._modal.allow_insecure_ws = true;
          this._modal.allowed_networks = (this._meta.private_lan_networks || []).join(", ");
        } else {
          this._modal.allow_insecure_ws = false;
          this._modal.allowed_networks = "";
        }
        this._render();
      });
    });

    const addPeerPairing = root.querySelector("[data-addpeer-pairing]");
    if (addPeerPairing && this._modal && this._modal.type === "addPeer") {
      addPeerPairing.addEventListener("input", () => {
        this._modal.pairing_code = addPeerPairing.value;
        const pos = addPeerPairing.selectionStart;
        this._render();
        const next = this.shadowRoot.querySelector("[data-addpeer-pairing]");
        if (next) {
          next.focus();
          if (pos !== null) next.setSelectionRange(pos, pos);
        }
      });
    }

    const pairingUrlInput = root.querySelector("[data-pairing-url]");
    if (pairingUrlInput && this._modal && this._modal.type === "pairingReady") {
      pairingUrlInput.addEventListener("input", () => {
        this._modal.targetUrl = pairingUrlInput.value.trim();
        const box = root.getElementById("pairing-code-box");
        if (box && this._modal.targetUrl) {
          box.textContent = encodePairingCode({
            url: this._modal.targetUrl,
            client_id: this._modal.peer_id,
            secret: this._modal.secret,
            allow_insecure_ws: this._modal.targetUrl.startsWith("ws://"),
          });
        }
      });
    }

    root.querySelectorAll("[data-addpeer-field]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._modal) return;
        this._modal[el.dataset.addpeerField] = el.value;
      });
    });

    root.querySelectorAll("[data-addpeer-check]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._modal) return;
        this._modal[el.dataset.addpeerCheck] = el.checked;
      });
    });

    // Export modal controls
    const entitySearch = root.getElementById("entity-search-input");
    if (entitySearch && this._modal && this._modal.type === "export") {
      entitySearch.addEventListener("input", () => {
        this._modal.search = entitySearch.value;
        const pos = entitySearch.selectionStart;
        this._render();
        const next = this.shadowRoot.getElementById("entity-search-input");
        if (next) {
          next.focus();
          if (pos !== null) next.setSelectionRange(pos, pos);
        }
      });
    }

    root.querySelectorAll("[data-domain-filter]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!this._modal) return;
        this._modal.domainFilter = el.dataset.domainFilter;
        this._render();
      });
    });

    root.querySelectorAll("[data-pick-entity]").forEach((el) => {
      el.addEventListener("click", () => this._selectEntityInModal(el.dataset.pickEntity));
    });

    root.querySelectorAll("[data-pick-mode]").forEach((el) => {
      el.addEventListener("click", () => this._setModeInModal(el.dataset.pickMode));
    });

    root.querySelectorAll("[data-toggle-attr]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._modal) return;
        if (el.checked) this._modal.attributes.add(el.dataset.toggleAttr);
        else this._modal.attributes.delete(el.dataset.toggleAttr);
      });
    });

    root.querySelectorAll("[data-toggle-svc]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._modal) return;
        const svc = el.dataset.toggleSvc;
        if (el.checked) {
          const defKeys =
            (this._meta.default_rw_services[this._modal.domain] &&
              this._meta.default_rw_services[this._modal.domain][svc]) ||
            [];
          this._modal.services[svc] = new Set(defKeys);
        } else {
          delete this._modal.services[svc];
        }
        this._render();
      });
    });

    root.querySelectorAll("[data-toggle-svc-param]").forEach((el) => {
      el.addEventListener("change", () => {
        if (!this._modal) return;
        const [svc, param] = el.dataset.toggleSvcParam.split(":");
        if (!this._modal.services[svc]) return;
        if (el.checked) this._modal.services[svc].add(param);
        else this._modal.services[svc].delete(param);
        this._render();
      });
    });

    root.querySelectorAll("[data-bound-min]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._modal) return;
        const p = el.dataset.boundMin;
        if (!this._modal.bounds[p]) this._modal.bounds[p] = { min: "", max: "" };
        this._modal.bounds[p].min = el.value;
      });
    });

    root.querySelectorAll("[data-bound-max]").forEach((el) => {
      el.addEventListener("input", () => {
        if (!this._modal) return;
        const p = el.dataset.boundMax;
        if (!this._modal.bounds[p]) this._modal.bounds[p] = { min: "", max: "" };
        this._modal.bounds[p].max = el.value;
      });
    });

    const enforceCond = root.querySelector("[data-toggle-enforce-cond]");
    if (enforceCond && this._modal) {
      enforceCond.addEventListener("change", () => {
        this._modal.enforce_conditions = enforceCond.checked;
      });
    }

    // Enter key convenience for pattern inputs
    ["add-include-input", "add-exclude-input", "custom-attr-input"].forEach((id) => {
      const inp = root.getElementById(id);
      if (inp) {
        inp.addEventListener("keydown", (e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            const btn = inp.parentElement && inp.parentElement.querySelector("button");
            if (btn) btn.click();
          }
        });
      }
    });
  }

  _styles() {
    return `
      :host {
        display: block;
        min-height: 100vh;
        background: var(--primary-background-color, #fafafa);
        color: var(--primary-text-color, #212121);
        font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, -apple-system, sans-serif);
        box-sizing: border-box;
      }
      *, *::before, *::after { box-sizing: border-box; }
      code {
        font-family: var(--code-font-family, ui-monospace, SFMono-Regular, Menlo, monospace);
        font-size: 0.85em;
        background: var(--secondary-background-color, rgba(127,127,127,0.12));
        padding: 1px 6px;
        border-radius: 6px;
      }
      .topbar {
        position: sticky;
        top: 0;
        z-index: 10;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 10px 20px;
        background: var(--app-header-background-color, var(--primary-color, #03a9f4));
        color: var(--app-header-text-color, #fff);
        border-bottom: 1px solid var(--divider-color, rgba(0,0,0,0.12));
      }
      .topbar-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
      .brand { display: flex; align-items: center; gap: 12px; min-width: 0; }
      .brand-icon { --mdc-icon-size: 28px; flex-shrink: 0; }
      .brand-title { font-size: 1.2rem; font-weight: 600; line-height: 1.2; }
      .brand-sub { font-size: 0.8rem; opacity: 0.82; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .topbar-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

      .container { max-width: 1180px; margin: 0 auto; padding: 20px; }

      .btn {
        display: inline-flex; align-items: center; justify-content: center; gap: 6px;
        border: 1px solid transparent; border-radius: 10px;
        padding: 8px 14px; font-size: 0.875rem; font-weight: 500;
        cursor: pointer; transition: background 0.15s, opacity 0.15s, border-color 0.15s;
        background: transparent; color: inherit;
      }
      .btn:disabled { opacity: 0.5; cursor: not-allowed; }
      .btn ha-icon { --mdc-icon-size: 18px; }
      .btn-sm { padding: 5px 10px; font-size: 0.82rem; border-radius: 8px; }
      .btn-lg { padding: 11px 20px; font-size: 0.95rem; }
      .btn-icon { padding: 7px; border-radius: 50%; min-width: 36px; height: 36px; font-size: 1.2rem; }
      .btn-primary {
        background: var(--primary-color, #03a9f4);
        color: var(--text-primary-color, #fff);
      }
      .topbar .btn-primary {
        background: rgba(255,255,255,0.2);
        color: var(--app-header-text-color, #fff);
        border-color: rgba(255,255,255,0.35);
      }
      .topbar .btn-primary:hover:not(:disabled) { background: rgba(255,255,255,0.3); }
      .btn-primary:hover:not(:disabled) { filter: brightness(1.08); }
      .btn-secondary {
        background: var(--card-background-color, #fff);
        color: var(--primary-text-color, #212121);
        border-color: var(--divider-color, rgba(127,127,127,0.3));
      }
      .topbar .btn-secondary {
        background: rgba(255,255,255,0.12);
        color: var(--app-header-text-color, #fff);
        border-color: rgba(255,255,255,0.25);
      }
      .btn-secondary:hover:not(:disabled) { background: var(--secondary-background-color, rgba(127,127,127,0.14)); }
      .btn-danger { background: var(--error-color, #db4437); color: #fff; }
      .btn-danger:hover:not(:disabled) { filter: brightness(1.08); }
      .btn-danger-ghost { color: var(--error-color, #db4437); }
      .btn-danger-ghost:hover:not(:disabled) { background: rgba(219, 68, 55, 0.12); }

      .alert {
        display: flex; flex-wrap: wrap; align-items: center; gap: 10px;
        padding: 12px 14px; border-radius: 12px; margin-bottom: 16px;
        font-size: 0.88rem; border: 1px solid transparent;
      }
      .alert-action { margin-left: auto; flex-shrink: 0; }
      .alert-error { background: rgba(219,68,55,0.12); border-color: rgba(219,68,55,0.35); color: var(--error-color, #db4437); }
      .alert-info { background: rgba(3,155,229,0.12); border-color: rgba(3,155,229,0.35); color: var(--info-color, #039be5); }
      .alert-warn { background: rgba(255,166,0,0.14); border-color: rgba(255,166,0,0.4); color: var(--warning-color, #c97a00); }
      .alert-close { margin-left: auto; background: none; border: none; color: inherit; font-size: 1.2rem; cursor: pointer; }

      .peer-strip {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
        gap: 12px;
        margin-bottom: 20px;
      }
      .peer-card {
        text-align: left;
        background: var(--card-background-color, #fff);
        color: var(--primary-text-color, #212121);
        border: 2px solid var(--ha-card-border-color, var(--divider-color, rgba(127,127,127,0.22)));
        border-radius: var(--ha-card-border-radius, 12px);
        padding: 14px 16px;
        cursor: pointer;
        transition: border-color 0.15s, box-shadow 0.15s, transform 0.1s;
      }
      .peer-card:hover { border-color: var(--primary-color, #03a9f4); }
      .peer-card.selected {
        border-color: var(--primary-color, #03a9f4);
        box-shadow: 0 0 0 2px rgba(3,169,244,0.18);
      }
      .peer-card-top { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
      .peer-name { font-weight: 600; font-size: 1rem; overflow: hidden; text-overflow: ellipsis; }
      .peer-card-bottom { display: flex; justify-content: space-between; align-items: center; font-size: 0.8rem; color: var(--secondary-text-color, #727272); gap: 8px; }

      .status-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
      .status-dot.online { background: var(--success-color, #4caf50); box-shadow: 0 0 0 3px rgba(76,175,80,0.22); }
      .status-dot.offline { background: var(--disabled-text-color, #9e9e9e); }
      .status-text.online { color: var(--success-color, #4caf50); font-weight: 500; }

      .pill {
        display: inline-flex; align-items: center; padding: 2px 8px;
        border-radius: 999px; font-size: 0.74rem; font-weight: 600; white-space: nowrap;
      }
      .pill-muted { background: var(--secondary-background-color, rgba(127,127,127,0.16)); color: var(--secondary-text-color, #666); }
      .pill-yaml { background: rgba(156,39,176,0.14); color: #ab47bc; }
      .pill-override { background: rgba(255,166,0,0.18); color: var(--warning-color, #c97a00); }
      .mode-ro { background: rgba(3,155,229,0.16); color: var(--info-color, #039be5); }
      .mode-rw { background: rgba(76,175,80,0.16); color: var(--success-color, #43a047); }
      .mode-exec { background: rgba(171,71,188,0.18); color: #ab47bc; }

      .tabs {
        display: flex; gap: 6px; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,0.22));
        margin-bottom: 18px; overflow-x: auto;
      }
      .tab {
        display: inline-flex; align-items: center; gap: 8px;
        padding: 10px 16px; border: none; background: transparent;
        color: var(--secondary-text-color, #727272); font-size: 0.92rem; font-weight: 500;
        border-bottom: 3px solid transparent; cursor: pointer; white-space: nowrap;
      }
      .tab ha-icon { --mdc-icon-size: 18px; }
      .tab:hover { color: var(--primary-text-color, #212121); }
      .tab.active {
        color: var(--primary-color, #03a9f4);
        border-bottom-color: var(--primary-color, #03a9f4);
      }
      .tab-badge {
        background: var(--secondary-background-color, rgba(127,127,127,0.16));
        border-radius: 999px; padding: 1px 8px; font-size: 0.76rem;
      }

      .section-header {
        display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
        gap: 12px; margin-bottom: 16px;
      }
      .section-desc { margin: 0 0 12px; color: var(--secondary-text-color, #727272); font-size: 0.9rem; line-height: 1.45; }
      .section-header .section-desc { margin: 0; max-width: 680px; }
      .section-controls { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

      .card {
        background: var(--card-background-color, #fff);
        border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127,127,127,0.2)));
        border-radius: var(--ha-card-border-radius, 12px);
        padding: 18px 20px;
        margin-bottom: 16px;
      }
      .card h3 { margin: 0 0 8px; font-size: 1.02rem; font-weight: 600; }
      .card-accent { border-left: 4px solid var(--primary-color, #03a9f4); }
      .card-danger { border-color: rgba(219,68,55,0.35); }
      .card-header-row { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
      .card-footer { margin-top: 16px; display: flex; justify-content: flex-end; gap: 8px; }

      .entity-list { display: flex; flex-direction: column; gap: 10px; }
      .entity-row {
        display: flex; align-items: center; justify-content: space-between; gap: 14px;
        background: var(--card-background-color, #fff);
        border: 1px solid var(--ha-card-border-color, var(--divider-color, rgba(127,127,127,0.2)));
        border-radius: 12px; padding: 12px 16px;
      }
      .card .entity-row { background: var(--secondary-background-color, rgba(127,127,127,0.06)); }
      .entity-row-muted { opacity: 0.72; }
      .entity-main { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
      .entity-icon-wrap {
        width: 38px; height: 38px; border-radius: 10px; flex-shrink: 0;
        display: flex; align-items: center; justify-content: center;
        background: var(--secondary-background-color, rgba(127,127,127,0.12));
        color: var(--primary-color, #03a9f4);
      }
      .entity-info { min-width: 0; flex: 1; }
      .entity-title-line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 4px; }
      .entity-name { font-weight: 600; font-size: 0.95rem; }
      .arrow-hint { font-size: 0.8rem; color: var(--secondary-text-color, #727272); }
      .entity-sub-line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 0.82rem; color: var(--secondary-text-color, #727272); }
      .state-chip {
        display: inline-flex; padding: 1px 8px; border-radius: 6px; font-size: 0.78rem;
        background: rgba(3,169,244,0.12); color: var(--primary-text-color, #212121);
      }
      .state-muted { background: var(--secondary-background-color, rgba(127,127,127,0.14)); color: var(--secondary-text-color, #727272); }
      .state-warn { background: rgba(255,166,0,0.2); color: var(--warning-color, #c97a00); }
      .meta-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
      .meta-chip {
        font-size: 0.78rem; padding: 3px 8px; border-radius: 8px;
        background: var(--secondary-background-color, rgba(127,127,127,0.12));
      }
      .meta-chip-ok { background: rgba(76,175,80,0.14); color: var(--success-color, #43a047); }
      .meta-chip-warn { background: rgba(255,166,0,0.16); color: var(--warning-color, #c97a00); }
      .entity-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }

      .switch { position: relative; display: inline-block; width: 42px; height: 24px; flex-shrink: 0; }
      .switch input { opacity: 0; width: 0; height: 0; }
      .slider {
        position: absolute; inset: 0; cursor: pointer; border-radius: 999px;
        background: var(--disabled-text-color, #9e9e9e); transition: 0.2s;
      }
      .slider::before {
        content: ""; position: absolute; width: 18px; height: 18px; left: 3px; bottom: 3px;
        border-radius: 50%; background: #fff; transition: 0.2s;
      }
      .switch input:checked + .slider { background: var(--primary-color, #03a9f4); }
      .switch input:checked + .slider::before { transform: translateX(18px); }
      .switch input:disabled + .slider { opacity: 0.5; cursor: not-allowed; }

      .input {
        width: 100%; padding: 9px 12px; border-radius: 10px;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.35));
        background: var(--primary-background-color, #fafafa);
        color: var(--primary-text-color, #212121);
        font-size: 0.9rem; font-family: inherit;
      }
      .input:focus { outline: none; border-color: var(--primary-color, #03a9f4); }
      .search-input { width: 240px; }
      .input-num { width: 100px; }

      .form-group { margin-bottom: 14px; }
      .field-label { display: block; font-size: 0.84rem; font-weight: 600; margin-bottom: 6px; }
      .field-hint { display: block; font-size: 0.78rem; color: var(--secondary-text-color, #727272); margin-top: 4px; }
      .two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
      .inline-add { display: flex; gap: 8px; align-items: center; }
      .checkbox-line { display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 0.9rem; margin: 8px 0; }
      .checkbox-row { display: flex; flex-wrap: wrap; gap: 8px; }
      .check-pill {
        display: inline-flex; align-items: center; gap: 6px; padding: 6px 10px;
        border-radius: 10px; cursor: pointer; font-size: 0.85rem;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.3));
        background: var(--primary-background-color, rgba(127,127,127,0.06));
      }
      .check-pill-sm { padding: 4px 8px; font-size: 0.8rem; }
      .check-pill-warn { border-color: rgba(255,166,0,0.55); }
      .warn-tag { font-size: 0.72rem; color: var(--warning-color, #c97a00); font-weight: 600; }

      .chip-box {
        display: flex; flex-wrap: wrap; gap: 6px; min-height: 36px; align-items: center;
        padding: 8px; border-radius: 10px; margin-bottom: 8px;
        background: var(--primary-background-color, rgba(127,127,127,0.06));
        border: 1px solid var(--divider-color, rgba(127,127,127,0.2));
      }
      .pattern-chip {
        display: inline-flex; align-items: center; gap: 4px; padding: 2px 6px 2px 8px;
        border-radius: 8px; background: rgba(3,169,244,0.14);
      }
      .pattern-chip-exclude { background: rgba(219,68,55,0.14); }
      .pattern-chip button {
        border: none; background: none; color: inherit; cursor: pointer;
        font-size: 1rem; line-height: 1; padding: 0 2px;
      }
      .preset-row { display: flex; flex-wrap: wrap; gap: 6px; }

      .pairing-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }
      .copy-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
      .yaml-pre {
        margin: 0; padding: 14px; border-radius: 10px; overflow-x: auto;
        background: var(--primary-background-color, rgba(0,0,0,0.06));
        border: 1px solid var(--divider-color, rgba(127,127,127,0.2));
        font-size: 0.84rem; line-height: 1.5;
      }
      .yaml-pre code { background: none; padding: 0; }

      .empty-card, .empty-inline {
        text-align: center; padding: 40px 20px;
        background: var(--card-background-color, #fff);
        border: 1px dashed var(--divider-color, rgba(127,127,127,0.35));
        border-radius: 14px;
      }
      .empty-icon { --mdc-icon-size: 54px; color: var(--primary-color, #03a9f4); margin-bottom: 8px; }
      .empty-inline-icon { --mdc-icon-size: 40px; color: var(--secondary-text-color, #727272); margin-bottom: 6px; }
      .empty-card h2, .empty-inline h3 { margin: 6px 0; }
      .empty-card p, .empty-inline p { max-width: 520px; margin: 0 auto 18px; color: var(--secondary-text-color, #727272); }

      .modal-backdrop {
        position: fixed; inset: 0; z-index: 100;
        background: rgba(0,0,0,0.55); display: flex; align-items: center; justify-content: center;
        padding: 16px;
      }
      .modal {
        width: 100%; max-width: 620px; max-height: 90vh;
        background: var(--card-background-color, #fff);
        color: var(--primary-text-color, #212121);
        border-radius: 16px; display: flex; flex-direction: column; overflow: hidden;
        box-shadow: 0 20px 50px rgba(0,0,0,0.35);
      }
      .modal-sm { max-width: 440px; }
      .modal-lg { max-width: 780px; }
      .modal-header {
        display: flex; align-items: center; justify-content: space-between;
        padding: 16px 20px; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,0.2));
      }
      .modal-header h2 { margin: 0; font-size: 1.12rem; }
      .modal-body { padding: 18px 20px; overflow-y: auto; flex: 1; }
      .modal-footer {
        display: flex; justify-content: flex-end; gap: 10px;
        padding: 14px 20px; border-top: 1px solid var(--divider-color, rgba(127,127,127,0.2));
      }

      .role-cards, .mode-cards {
        display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 10px; margin-bottom: 16px;
      }
      .role-card, .mode-card {
        text-align: left; padding: 12px 14px; border-radius: 12px; cursor: pointer;
        border: 2px solid var(--divider-color, rgba(127,127,127,0.25));
        background: var(--primary-background-color, rgba(127,127,127,0.05));
        color: inherit; display: flex; flex-direction: column; gap: 4px;
      }
      .role-card ha-icon { --mdc-icon-size: 24px; color: var(--primary-color, #03a9f4); margin-bottom: 4px; }
      .role-card span, .mode-card span { font-size: 0.78rem; color: var(--secondary-text-color, #727272); line-height: 1.35; }
      .role-card.active, .mode-card.active {
        border-color: var(--primary-color, #03a9f4);
        background: rgba(3,169,244,0.08);
      }
      .mode-card.disabled { opacity: 0.45; cursor: not-allowed; }

      .modal-step { margin-bottom: 18px; }
      .modal-step h3 { margin: 0 0 10px; font-size: 0.96rem; font-weight: 600; }
      .sub-section {
        margin-top: 14px; padding-top: 12px;
        border-top: 1px solid var(--divider-color, rgba(127,127,127,0.16));
      }
      .sub-section h4 { margin: 0 0 4px; font-size: 0.88rem; }

      .domain-pills { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }
      .domain-pill {
        border: 1px solid var(--divider-color, rgba(127,127,127,0.28));
        background: transparent; color: inherit; border-radius: 999px;
        padding: 4px 10px; font-size: 0.78rem; cursor: pointer;
      }
      .domain-pill.active {
        background: var(--primary-color, #03a9f4);
        color: var(--text-primary-color, #fff);
        border-color: transparent;
      }

      .entity-picker-list {
        max-height: 220px; overflow-y: auto; border-radius: 10px;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.25));
        background: var(--primary-background-color, rgba(127,127,127,0.04));
      }
      .picker-item {
        width: 100%; display: flex; align-items: center; gap: 10px; text-align: left;
        padding: 9px 12px; border: none; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,0.12));
        background: transparent; color: inherit; cursor: pointer;
      }
      .picker-item:hover { background: rgba(3,169,244,0.08); }
      .picker-item.selected { background: rgba(3,169,244,0.16); }
      .picker-item ha-icon { --mdc-icon-size: 20px; color: var(--primary-color, #03a9f4); flex-shrink: 0; }
      .picker-item-text { display: flex; flex-direction: column; min-width: 0; flex: 1; }
      .picker-name { font-weight: 500; font-size: 0.88rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .picker-sub { font-size: 0.76rem; color: var(--secondary-text-color, #727272); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .picker-right { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }

      .selected-entity-banner {
        display: flex; align-items: center; gap: 12px; padding: 12px 14px;
        border-radius: 10px; margin-bottom: 16px;
        background: rgba(3,169,244,0.1); border: 1px solid rgba(3,169,244,0.3);
      }
      .selected-entity-banner ha-icon { --mdc-icon-size: 24px; color: var(--primary-color, #03a9f4); }
      .selected-entity-banner div { display: flex; flex-direction: column; gap: 2px; }

      .svc-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; margin-top: 8px; }
      .svc-card {
        padding: 10px 12px; border-radius: 10px;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.24));
        background: var(--primary-background-color, rgba(127,127,127,0.04));
      }
      .svc-card.active { border-color: var(--primary-color, #03a9f4); background: rgba(3,169,244,0.06); }
      .svc-params { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; padding-left: 22px; }

      .bounds-list { display: flex; flex-direction: column; gap: 8px; margin-top: 8px; }
      .bound-row { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
      .bound-name { min-width: 190px; font-size: 0.86rem; }
      .bound-field { display: inline-flex; align-items: center; gap: 6px; font-size: 0.82rem; }

      .muted { color: var(--secondary-text-color, #727272); font-size: 0.84rem; }
      .pad { padding: 16px; }
      .spinner {
        width: 32px; height: 32px; border-radius: 50%; margin: 0 auto 12px;
        border: 3px solid var(--divider-color, rgba(127,127,127,0.25));
        border-top-color: var(--primary-color, #03a9f4);
        animation: spin 0.8s linear infinite;
      }
      @keyframes spin { to { transform: rotate(360deg); } }

      .toast {
        position: fixed; right: 20px; bottom: 20px; z-index: 200;
        background: var(--primary-text-color, #323232);
        color: var(--primary-background-color, #fff);
        padding: 10px 18px; border-radius: 10px; font-size: 0.88rem;
        box-shadow: 0 6px 20px rgba(0,0,0,0.28);
      }

      @media (max-width: 680px) {
        .topbar { padding: 10px 12px; }
        .brand-sub { display: none; }
        .container { padding: 12px; }
        .entity-row { flex-direction: column; align-items: stretch; }
        .entity-actions { justify-content: flex-end; }
        .search-input { width: 100%; }
      }
    `;
  }
}

if (!customElements.get("peer-link-panel")) {
  customElements.define("peer-link-panel", PeerLinkPanel);
}
