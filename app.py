# ****************************************************************
# Nom........ : app.py
# Rôle........ : Application Streamlit pour éditer les métadonnées
#                EXIF 
# Auteur...... : Jade Colombo
# Version..... : V1.0 du 15/07/2026
# Licence..... : Réalisé dans le cadre du cours OC 
# Compilation. : Aucune 
# Usage....... : streamlit run app.py
# ****************************************************************

import streamlit as st
from PIL import Image
import piexif
import io


# Convertit un angle décimal en format EXIF (degrés, minutes, secondes)
def dd_to_dms_rational(deg_decimal):
    deg_decimal = abs(deg_decimal)
    degrees = int(deg_decimal)
    minutes_float = (deg_decimal - degrees) * 60
    minutes = int(minutes_float)
    seconds_float = (minutes_float - minutes) * 60
    seconds_num = int(round(seconds_float * 100))
    return ((degrees, 1), (minutes, 1), (seconds_num, 100))


#Convertit un format EXIF (DMS) en angle décimal
def dms_to_dd(dms, ref):
    degrees = dms[0][0] / dms[0][1]
    minutes = dms[1][0] / dms[1][1]
    seconds = dms[2][0] / dms[2][1]
    dd = degrees + minutes / 60 + seconds / 3600
    if ref in ["S", "W"]:
        dd = -dd
    return dd


# Liste des métadonnées EXIF éditables 
EDITABLE_TAGS = [
    ("0th", piexif.ImageIFD.ImageDescription, "Description de l'image", "ascii"),
    ("0th", piexif.ImageIFD.Make, "Marque de l'appareil (Make)", "ascii"),
    ("0th", piexif.ImageIFD.Model, "Modèle de l'appareil (Model)", "ascii"),
    ("0th", piexif.ImageIFD.Software, "Logiciel (Software)", "ascii"),
    ("0th", piexif.ImageIFD.Artist, "Auteur (Artist)", "ascii"),
    ("0th", piexif.ImageIFD.Copyright, "Copyright", "ascii"),
    ("0th", piexif.ImageIFD.DateTime, "Date de modification (YYYY:MM:DD HH:MM:SS)", "ascii"),
    ("Exif", piexif.ExifIFD.DateTimeOriginal, "Date de prise de vue originale", "ascii"),
    ("Exif", piexif.ExifIFD.LensMake, "Marque de l'objectif (LensMake)", "ascii"),
    ("Exif", piexif.ExifIFD.LensModel, "Modèle de l'objectif (LensModel)", "ascii"),
    ("Exif", piexif.ExifIFD.ISOSpeedRatings, "Sensibilité ISO", "int"),
    ("Exif", piexif.ExifIFD.FocalLength, "Longueur focale (mm)", "rational"),
]


# Lit la valeur actuelle d'un tag EXIF pour pré-remplir le formulaire
def decode_existing_value(exif_dict, ifd, tag, value_type):
    raw = exif_dict.get(ifd, {}).get(tag)
    if raw is None:
        return ""
    if value_type == "ascii":
        return raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)
    if value_type == "int":
        return str(raw)
    if value_type == "rational":
        try:
            return str(round(raw[0] / raw[1], 3))
        except (ZeroDivisionError, TypeError, IndexError):
            return ""
    return str(raw)


# Convertit le texte saisi par l'utilisateur vers le format attendu par piexif
def encode_new_value(text_value, value_type):
    text_value = text_value.strip()
    if value_type == "ascii":
        return text_value.encode()
    if value_type == "int":
        return int(text_value) if text_value else 0
    if value_type == "rational":
        decimal_value = float(text_value) if text_value else 0.0
        return (int(round(decimal_value * 1000)), 1000)
    return text_value.encode()


# Configuration de la page
st.set_page_config(page_title="TP4 - EXIF & Cartes", layout="centered")
st.title("Éditeur EXIF & Cartographie")
st.write("Exercice 4.2")

# Upload de l'image
uploaded_file = st.file_uploader(
    "Choisis une photo (JPEG)",
    type=["jpg", "jpeg"]
)

if uploaded_file is not None:

    image = Image.open(uploaded_file)
    st.image(image, caption="Image chargée", use_container_width=True)

    # Lecture des EXIF 
    uploaded_file.seek(0)
    image_bytes = uploaded_file.read()

    try:
        exif_dict = piexif.load(image_bytes)
    except Exception as e:
        st.warning(f"Impossible de lire les EXIF de cette image : {e}")
        exif_dict = None

    if exif_dict is not None:

        # Affichage en lecture seule des métadonnées actuelles
        st.subheader("Métadonnées EXIF actuelles")
        for ifd_name in ["0th", "Exif", "GPS"]:
            st.markdown(f"**Section `{ifd_name}`**")
            ifd_data = exif_dict.get(ifd_name, {})
            if not ifd_data:
                st.caption("(vide)")
                continue
            rows = []
            for tag_id, value in ifd_data.items():
                tag_name = piexif.TAGS[ifd_name].get(tag_id, {}).get("name", f"Tag_{tag_id}")
                rows.append({"Tag": tag_name, "Valeur brute": str(value)})
            st.table(rows)

        #Formulaire complet d'édition des métadonnées 
        st.subheader("Formulaire complet — éditer les métadonnées EXIF")
        st.caption("Modifie les champs que tu veux, laisse les autres vides.")

        with st.form("exif_general_form"):
            new_values = {}
            for ifd, tag, label, value_type in EDITABLE_TAGS:
                current = decode_existing_value(exif_dict, ifd, tag, value_type)
                new_values[(ifd, tag, value_type)] = st.text_input(label, value=current)
            exif_submitted = st.form_submit_button("Mettre à jour ces métadonnées")

        if exif_submitted:
            for (ifd, tag, value_type), text_value in new_values.items():
                if text_value.strip() == "":
                    continue
                try:
                    exif_dict[ifd][tag] = encode_new_value(text_value, value_type)
                except ValueError:
                    st.error(f"Valeur invalide : '{text_value}'")
                    st.stop()

            exif_bytes_general = piexif.dump(exif_dict)
            output_buffer_general = io.BytesIO()
            image.save(output_buffer_general, format="jpeg", exif=exif_bytes_general)
            output_buffer_general.seek(0)

            st.success("Métadonnées EXIF mises à jour.")
            st.download_button(
                label="Télécharger l'image avec les nouvelles métadonnées",
                data=output_buffer_general,
                file_name="photo_exif_modifiee.jpg",
                mime="image/jpeg",
                key="download_general",
            )

        #Modification des tags GPS 
        gps_data = exif_dict.get("GPS", {})
        default_lat, default_lon = 0.0, 0.0
        if gps_data:
            try:
                lat_ref = gps_data[piexif.GPSIFD.GPSLatitudeRef].decode()
                lon_ref = gps_data[piexif.GPSIFD.GPSLongitudeRef].decode()
                default_lat = dms_to_dd(gps_data[piexif.GPSIFD.GPSLatitude], lat_ref)
                default_lon = dms_to_dd(gps_data[piexif.GPSIFD.GPSLongitude], lon_ref)
            except KeyError:
                pass

        st.subheader("Modifier la position GPS de la photo")
        st.caption("Saisis ta position actuelle en degrés décimaux")

        with st.form("gps_form"):
            new_lat = st.number_input(
                "Latitude (positif = Nord, négatif = Sud)",
                min_value=-90.0, max_value=90.0,
                value=default_lat, format="%.6f"
            )
            new_lon = st.number_input(
                "Longitude (positif = Est, négatif = Ouest)",
                min_value=-180.0, max_value=180.0,
                value=default_lon, format="%.6f"
            )
            submitted = st.form_submit_button("Mettre à jour les GPS de l'image")

        if submitted:
            lat_ref = "N" if new_lat >= 0 else "S"
            lon_ref = "E" if new_lon >= 0 else "W"

            new_gps_ifd = {
                piexif.GPSIFD.GPSLatitudeRef: lat_ref,
                piexif.GPSIFD.GPSLatitude: dd_to_dms_rational(new_lat),
                piexif.GPSIFD.GPSLongitudeRef: lon_ref,
                piexif.GPSIFD.GPSLongitude: dd_to_dms_rational(new_lon),
            }
            exif_dict["GPS"] = new_gps_ifd

            exif_bytes = piexif.dump(exif_dict)
            output_buffer = io.BytesIO()
            image.save(output_buffer, format="jpeg", exif=exif_bytes)
            output_buffer.seek(0)

            st.success(f"GPS mis à jour : {new_lat:.6f}, {new_lon:.6f}")
            st.download_button(
                label="Télécharger l'image modifiée",
                data=output_buffer,
                file_name="photo_gps_modifiee.jpg",
                mime="image/jpeg",
            )

else:
    st.info("Charge une image pour voir ses métadonnées EXIF.")
