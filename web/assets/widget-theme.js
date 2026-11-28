const widgetTheme = (() => {
  const fonts = new Map([
    ["system", 'system-ui, -apple-system, "Segoe UI", sans-serif'],
    ["arial", "Arial, sans-serif"],
    ["georgia", 'Georgia, "Times New Roman", serif'],
  ]);

  function readableInk(color) {
    const [r, g, b] = color.slice(1).match(/../g).map(hex => {
      const srgb = parseInt(hex, 16) / 255;
      return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
    });
    const luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    return (luminance + 0.05) / 0.05 >= 1.05 / (luminance + 0.05) ? "#000" : "#fff";
  }

  function apply(theme, root = document.documentElement) {
    if (!theme || !root) return;
    const {accent_color, background_color, font_family, font_size, desktop_width} = theme;
    const hex = /^#[\da-f]{6}$/i;
    if (!hex.test(accent_color) || !hex.test(background_color) || !fonts.has(font_family)
        || !Number.isInteger(font_size) || !Number.isInteger(desktop_width)) return;
    const properties = {
      "--widget-accent": accent_color,
      "--widget-on-accent": readableInk(accent_color),
      "--widget-background": background_color,
      "--widget-ink": readableInk(background_color),
      "--widget-font": fonts.get(font_family),
      "--widget-text-size": `${font_size}px`,
      "--widget-width": `${desktop_width}px`,
    };
    for (const [name, value] of Object.entries(properties)) root.style.setProperty(name, value);
    root.dataset.widgetTheme = "";
  }

  async function load() {
    const response = await fetch(document.documentElement.dataset.themeEndpoint);
    if (response.ok) return (await response.json()).theme;
  }

  return {apply, load};
})();
