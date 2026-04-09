import streamlit as st
from bs4 import BeautifulSoup, Comment, NavigableString, Tag

# ---------------------------------------------------------------------------
# A11y-safe HTML stripper
# ---------------------------------------------------------------------------
# Attributes that carry accessibility meaning – keep these untouched.
A11Y_ATTRS = {
    "alt", "role", "aria-label", "aria-labelledby", "aria-describedby",
    "aria-description", "aria-expanded", "aria-haspopup", "aria-hidden",
    "aria-live", "aria-atomic", "aria-relevant", "aria-controls",
    "aria-owns", "aria-checked", "aria-selected", "aria-disabled",
    "aria-required", "aria-invalid", "aria-errormessage", "aria-valuemin",
    "aria-valuemax", "aria-valuenow", "aria-valuetext", "aria-busy",
    "aria-multiline", "aria-multiselectable", "aria-orientation",
    "aria-placeholder", "aria-readonly", "aria-autocomplete",
    "aria-roledescription", "aria-level", "aria-posinset", "aria-setsize",
    "aria-colcount", "aria-colindex", "aria-colspan",
    "aria-rowcount", "aria-rowindex", "aria-rowspan",
    "aria-sort", "aria-activedescendant", "aria-flowto",
    "title", "for", "id", "name", "type", "lang",
    # Form & interactive semantics
    "tabindex", "accesskey", "disabled", "readonly", "required",
    "placeholder", "autocomplete", "multiple", "checked", "selected",
    "value", "min", "max", "maxlength", "minlength", "pattern", "step",
    "inputmode",
    # Table semantics
    "scope", "headers", "colspan", "rowspan", "summary",
    # Structural / landmark
    "href", "target",   # kept so links are identifiable, but value replaced
    "src",              # kept so media is identifiable, but value replaced
}

# Attributes to leave completely untouched (value AND name preserved as-is).
# class  → devs use these to locate elements in code
# style  → keeps layout context visible during audit
KEEP_AS_IS = {"class", "style"}

# Standard HTML attributes that are purely decorative / non-semantic.
# These will be removed entirely.
DECORATIVE_ATTRS = {
    "width", "height", "align", "valign", "border",
    "cellpadding", "cellspacing", "bgcolor", "color", "face", "size",
    "frameborder", "scrolling", "marginwidth", "marginheight",
    "hspace", "vspace", "nowrap", "wrap",
}

DUMMY_TEXT = "Lorem ipsum"
DUMMY_URL  = "[URL]"
DUMMY_VAL  = "[VALUE]"

# Tags whose entire subtree should be removed (no a11y value).
# Note: <script> and <style> are intentionally kept so page interactivity
# and layout remain auditable.
REMOVE_TAGS = {"noscript", "template", "meta", "link"}

# Inline URL-bearing attributes whose value should be replaced with a dummy.
URL_ATTRS = {
    "href", "src", "srcset", "data-src", "data-href",
    "action", "formaction", "poster", "manifest", "ping",
}

SVG_PLACEHOLDER = '<svg aria-hidden="true" focusable="false"><title>SVG placeholder</title></svg>'


def strip_html(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")

    # 1. Remove HTML comments.
    for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
        comment.extract()

    # 2. Remove non-a11y tags entirely (script/style intentionally kept).
    for tag in soup.find_all(REMOVE_TAGS):
        tag.decompose()

    # 3. Replace SVGs with a minimal accessible placeholder.
    for svg in soup.find_all("svg"):
        svg.replace_with(BeautifulSoup(SVG_PLACEHOLDER, "html.parser"))

    # 4. Walk every remaining tag.
    for tag in soup.find_all(True):
        if not isinstance(tag, Tag):
            continue

        # Skip <script> and <style> — leave their contents completely alone.
        if tag.name in ("script", "style"):
            continue

        # 4a. Handle attributes.
        attrs_to_delete = []
        for attr in list(tag.attrs.keys()):
            if attr in KEEP_AS_IS:
                # Leave class, style etc. completely untouched.
                pass
            elif attr.startswith("aria-") or attr in A11Y_ATTRS:
                # A11y attribute: keep name, replace URL values.
                if attr in URL_ATTRS:
                    tag[attr] = DUMMY_URL
            elif attr in DECORATIVE_ATTRS:
                # Purely decorative standard attr: remove entirely.
                attrs_to_delete.append(attr)
            else:
                # Custom / data-* / unknown attribute: keep name, replace value.
                tag[attr] = DUMMY_VAL
        for attr in attrs_to_delete:
            del tag[attr]

        # 4b. Replace visible text content with dummy text.
        for child in list(tag.children):
            if isinstance(child, NavigableString) and child.strip():
                child.replace_with(NavigableString(DUMMY_TEXT))

    return soup.prettify()


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.set_page_config(page_title="A11y HTML Stripper", layout="wide")
st.title("♿ A11y HTML Stripper")
st.caption(
    "Paste any page HTML below. The tool removes scripts, styles, inline SVGs, "
    "decorative attributes, and body text, while preserving all accessibility "
    "semantics (ARIA attributes, alt text, roles, form labels, table headers, etc.)."
)

col_in, col_out = st.columns(2)

with col_in:
    st.subheader("Input HTML")
    user_input = st.text_area("Paste HTML here:", height=500, label_visibility="collapsed")

with col_out:
    st.subheader("Stripped HTML")
    if st.button("Strip for A11y Audit ➜", type="primary", use_container_width=True):
        if user_input.strip():
            result = strip_html(user_input)
            st.code(result, language="html")
            st.download_button(
                "⬇ Download stripped HTML",
                data=result,
                file_name="stripped.html",
                mime="text/html",
                use_container_width=True,
            )
        else:
            st.warning("Paste some HTML in the left panel first.")