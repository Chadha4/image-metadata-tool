import streamlit as st
from PIL import Image, ExifTags
import piexif
import json
import io

st.title("🖼️ Image Metadata Extractor & Cleaner")

uploaded_file = st.file_uploader("Upload an image (JPEG recommended)", type=["jpg", "jpeg", "png"])


# ---------- EXIF PROCESSING HELPERS ----------

def clean_exif(exif):
    """Convert EXIF IDs to readable tag names."""
    readable = {}
    for ifd, data in exif.items():
        if isinstance(data, dict):
            section = {}
            for tag_id, value in data.items():
                tag_name = ExifTags.TAGS.get(tag_id, f"Unknown-{tag_id}")
                if isinstance(value, bytes):
                    try:
                        value = value.decode()
                    except:
                        value = str(value)
                section[tag_name] = value
            readable[ifd] = section
    return readable


def gps_to_decimal(gps_data):
    """Convert GPS EXIF to decimal coordinates."""
    def convert(coord, ref):
        d, m, s = coord
        degrees = d[0] / d[1]
        minutes = m[0] / m[1]
        seconds = s[0] / s[1]
        decimal = degrees + (minutes / 60) + (seconds / 3600)
        if ref in ['S', 'W']:
            decimal *= -1
        return decimal

    try:
        lat = convert(gps_data['GPSLatitude'], gps_data['GPSLatitudeRef'])
        lon = convert(gps_data['GPSLongitude'], gps_data['GPSLongitudeRef'])
        return lat, lon
    except:
        return None, None


# ---------- MAIN APP ----------

if uploaded_file:
    img = Image.open(uploaded_file)
    st.image(img, caption="Uploaded Image", use_column_width=True)

    # ---------- EXTRACT METADATA ----------
    st.subheader("📄 Extracted Metadata")

    try:
        raw_exif = piexif.load(img.info.get("exif", b""))
        readable_exif = clean_exif(raw_exif)

        if not any(readable_exif.values()):
            st.info("No EXIF metadata found.")
        else:
            # Download EXIF as JSON
            st.download_button(
                "Download EXIF as JSON",
                data=json.dumps(readable_exif, indent=4),
                file_name="exif_metadata.json",
                mime="application/json"
            )

            # Display metadata sections
            for section_name, tags in readable_exif.items():
                if tags:
                    with st.expander(f"{section_name} Metadata"):
                        st.table(
                            [{"Tag": k, "Value": v} for k, v in tags.items()]
                        )

                        # GPS special handling
                        if section_name.lower() == "gps":
                            if (
                                "GPSLatitude" in tags and "GPSLatitudeRef" in tags and
                                "GPSLongitude" in tags and "GPSLongitudeRef" in tags
                            ):
                                lat, lon = gps_to_decimal(tags)
                                if lat and lon:
                                    st.markdown("### GPS Position")
                                    st.write(f"Latitude: **{lat}**")
                                    st.write(f"Longitude: **{lon}**")
                                    st.markdown(
                                        f"[Open in Google Maps](https://maps.google.com/?q={lat},{lon})"
                                    )

    except Exception:
        st.info("No EXIF metadata found.")

    # ---------- CLEAN IMAGE ----------
    st.subheader("🧹 Remove Metadata")

    if st.button("Download Image Without Metadata"):
        # Remove metadata by reconstructing a clean image
        clean_img = Image.new(img.mode, img.size)
        clean_img.putdata(list(img.getdata()))

        buf = io.BytesIO()
        clean_img.save(buf, format="JPEG")
        byte_img = buf.getvalue()

        st.download_button(
            "Download Clean Image",
            data=byte_img,
            file_name="clean_image.jpg",
            mime="image/jpeg"
        )
