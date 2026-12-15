document.addEventListener("DOMContentLoaded", function () {
  const form = document.querySelector(".service-request-form");
  if (!form) return;

  const locationSelect = form.querySelector('[data-request-level="location"]');
  const equipmentSelect = form.querySelector('[data-request-level="equipment"]');
  const sectionSelect = form.querySelector('[data-request-level="section"]');
  const nodeSelect = form.querySelector('[data-request-level="node"]');
  const optionsUrl = form.dataset.optionsUrl;

  const childConfig = [
    { parent: locationSelect, child: equipmentSelect, kind: "equipment" },
    { parent: equipmentSelect, child: sectionSelect, kind: "section" },
    { parent: sectionSelect, child: nodeSelect, kind: "node" },
  ];

  function resetSelect(select) {
    select.replaceChildren(new Option(select.options[0].text, ""));
    select.disabled = true;
  }

  async function loadOptions(parent, child, kind, preserveSelection) {
    const selectedValue = preserveSelection ? child.value : "";
    resetSelect(child);
    if (!parent.value) return;

    const url = optionsUrl
      .replace("kind/0/", `${kind}/${encodeURIComponent(parent.value)}/`);
    const response = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
    if (!response.ok) {
      throw new Error("Не удалось загрузить список оборудования.");
    }

    const options = await response.json();
    for (const option of options) {
      child.add(new Option(option.name, option.id));
    }
    child.disabled = false;
    if (selectedValue) child.value = selectedValue;
  }

  function resetDescendants(select) {
    let resetNext = false;
    for (const config of childConfig) {
      if (resetNext) resetSelect(config.child);
      if (config.parent === select) {
        resetSelect(config.child);
        resetNext = true;
      }
    }
  }

  for (const config of childConfig) {
    config.parent.addEventListener("change", function () {
      resetDescendants(config.parent);
      loadOptions(config.parent, config.child, config.kind, false).catch(function () {
        window.alert("Не удалось загрузить список. Обновите страницу и попробуйте снова.");
      });
    });
  }

  async function restoreOptions() {
    for (const config of childConfig) {
      if (config.parent.value) {
        await loadOptions(config.parent, config.child, config.kind, true);
      }
    }
  }

  restoreOptions().catch(function () {
    window.alert("Не удалось загрузить списки оборудования.");
  });
});
