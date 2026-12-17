using UnityEngine;
using UnityEngine.UI;

namespace StarsPlanetsAndMoons {
    [DefaultExecutionOrder(100)]
    public class AtmosphereView : MonoBehaviour {
        [SerializeField] private SolarSimulation simulation;
        [SerializeField] private JourneyCamera journey;
        [SerializeField] private LocalView localView;
        [SerializeField] private Camera viewCamera;

        [Header("Cloud deck")]
        [SerializeField] private GameObject cloudDeck;
        [SerializeField] private float cloudDeckFromAltitude = 900f;

        [Header("Cloud veil")]
        [SerializeField] private GameObject veil;
        [SerializeField] private Graphic veilBase;
        [SerializeField] private RawImage[] veilWisps;
        [SerializeField, Range(0.02f, 0.3f)] private float baseHalfWidth = 0.035f;
        [SerializeField, Range(0.02f, 0.3f)] private float wispHalfWidth = 0.07f;
        [SerializeField] private float wispMagnification = 3f;
        [SerializeField] private float wispLayerSpread = 0.7f;
        [SerializeField] private Color dayCloudColor = new Color(0.95f, 0.96f, 0.98f);
        [SerializeField] private Color twilightCloudColor = new Color(1f, 0.7f, 0.62f);
        [SerializeField] private Color nightCloudColor = new Color(0.06f, 0.07f, 0.1f);
        [SerializeField, Range(0f, 1f)] private float twilightTint = 0.8f;

        [Header("Upper atmosphere")]
        [SerializeField] private Graphic haze;
        [SerializeField, Range(0f, 1f)] private float hazeOpacity = 0.5f;
        [SerializeField, Range(0.05f, 1f)] private float hazeClearsAt = 0.35f;
        [SerializeField] private Color dayHazeColor = new Color(0.55f, 0.72f, 0.95f);
        [SerializeField] private Color nightHazeColor = new Color(0.03f, 0.05f, 0.12f);
        [SerializeField, Range(0.05f, 1f)] private float upperSkyClearsAt = 0.6f;
        [SerializeField] private Color dayUpperSkyColor = new Color(0.12f, 0.3f, 0.75f);
        [SerializeField] private Color nightUpperSkyColor = new Color(0.01f, 0.015f, 0.04f);

        private static readonly int upperSkyId = Shader.PropertyToID("_StorybookUpperSky");

        private void LateUpdate() {
            float elevation = simulation.HomeSunElevationSine;
            float daylight = localView.DaylightAt(elevation);
            float twilight = localView.TwilightAt(elevation);

            cloudDeck.SetActive(viewCamera.transform.position.y > cloudDeckFromAltitude);
            ApplyVeil(daylight, twilight);
            ApplyUpperAtmosphere(daylight);
        }

        private void ApplyVeil(float daylight, float twilight) {
            float offset = journey.Zoom - journey.HandoffZoom;
            float baseAlpha = Envelope(offset, baseHalfWidth);
            float wispAlpha = Envelope(offset, wispHalfWidth);
            bool visible = baseAlpha > 0f || wispAlpha > 0f;
            if (veil.activeSelf != visible) {
                veil.SetActive(visible);
            }
            if (!visible) {
                return;
            }

            Color cloud = Color.Lerp(nightCloudColor, dayCloudColor, daylight);
            cloud = Color.Lerp(cloud, twilightCloudColor * Mathf.Lerp(0.55f, 1f, daylight), twilight * twilightTint);
            veilBase.color = WithAlpha(cloud, baseAlpha);

            float progress = Mathf.InverseLerp(-wispHalfWidth, wispHalfWidth, offset);
            for (int wispIndex = 0; wispIndex < veilWisps.Length; wispIndex++) {
                float layer = 1f + wispIndex * wispLayerSpread;
                float size = 1f / Mathf.Lerp(1f, wispMagnification * layer, progress);
                Vector2 centre = new Vector2(0.5f + wispIndex * 0.37f, 0.5f + wispIndex * 0.21f);
                float width = size * viewCamera.aspect;
                veilWisps[wispIndex].uvRect = new Rect(centre.x - width * 0.5f, centre.y - size * 0.5f, width, size);
                veilWisps[wispIndex].color = WithAlpha(cloud, wispAlpha);
            }
        }

        private void ApplyUpperAtmosphere(float daylight) {
            float progress = journey.InPlanetView ? journey.PlanetProgress : 0f;
            float hazeAlpha = journey.InPlanetView ? hazeOpacity * (1f - Mathf.SmoothStep(0f, 1f, progress / hazeClearsAt)) : 0f;
            bool hazeVisible = hazeAlpha > 0f;
            if (haze.gameObject.activeSelf != hazeVisible) {
                haze.gameObject.SetActive(hazeVisible);
            }
            if (hazeVisible) {
                haze.color = WithAlpha(Color.Lerp(nightHazeColor, dayHazeColor, daylight), hazeAlpha);
            }

            Color upperSky = Color.Lerp(nightUpperSkyColor, dayUpperSkyColor, daylight);
            upperSky.a = 1f - Mathf.SmoothStep(0f, 1f, progress / upperSkyClearsAt);
            Shader.SetGlobalColor(upperSkyId, upperSky);
        }

        private static float Envelope(float offset, float halfWidth) {
            return 1f - Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(Mathf.Abs(offset) / halfWidth));
        }

        private static Color WithAlpha(Color color, float alpha) {
            color.a = alpha;
            return color;
        }
    }
}
