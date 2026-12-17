using UnityEngine;
using UnityEngine.Rendering;

namespace StarsPlanetsAndMoons {
    public class LocalView : MonoBehaviour {
        [SerializeField] private SolarSimulation simulation;
        [SerializeField] private Camera viewCamera;
        [SerializeField] private Light sunLight;
        [SerializeField] private GameObject[] nightObjects;

        [Header("Sun")]
        [SerializeField] private float sunIntensity = 1.3f;
        [SerializeField] private Color horizonSunColor = new Color(1f, 0.55f, 0.3f);
        [SerializeField] private Color highSunColor = new Color(1f, 0.96f, 0.88f);

        [Header("Ambient")]
        [SerializeField] private Color daySkyAmbient = new Color(0.55f, 0.65f, 0.85f);
        [SerializeField] private Color dayEquatorAmbient = new Color(0.55f, 0.58f, 0.62f);
        [SerializeField] private Color dayGroundAmbient = new Color(0.3f, 0.3f, 0.28f);
        [SerializeField] private Color nightSkyAmbient = new Color(0.05f, 0.07f, 0.14f);
        [SerializeField] private Color nightEquatorAmbient = new Color(0.04f, 0.05f, 0.1f);
        [SerializeField] private Color nightGroundAmbient = new Color(0.02f, 0.02f, 0.035f);

        [Header("Fog")]
        [SerializeField] private float fogDensity = 0.0003f;
        [SerializeField] private float fogFalloffAltitude = 150f;
        [SerializeField] private Color dayFog = new Color(0.7f, 0.8f, 0.92f);
        [SerializeField] private Color twilightFog = new Color(0.9f, 0.5f, 0.35f);
        [SerializeField] private Color nightFog = new Color(0.02f, 0.025f, 0.05f);
        [SerializeField] private float highHazeDensity = 0.0004f;
        [SerializeField] private float highHazeStartAltitude = 300f;
        [SerializeField] private float highHazeFullAltitude = 1800f;

        [Header("Sky")]
        [SerializeField] private float skyFullAltitude = 1800f;

        [Header("Thresholds (sine of sun elevation)")]
        [SerializeField] private float nightLightsBelow = 0.02f;
        [SerializeField] private float twilightWidth = 0.25f;
        [SerializeField] private float fullNightBelow = -0.1f;
        [SerializeField] private float fullDayAbove = 0.25f;

        private static readonly int skySunDirectionId = Shader.PropertyToID("_StorybookSunDirection");
        private static readonly int skyDaylightId = Shader.PropertyToID("_StorybookDaylight");
        private static readonly int skyTwilightId = Shader.PropertyToID("_StorybookTwilight");
        private static readonly int skyAltitudeId = Shader.PropertyToID("_StorybookAltitude");
        private static readonly int skyLocalToSpaceId = Shader.PropertyToID("_StorybookLocalToSpace");

        private void OnEnable() {
            RenderSettings.sun = sunLight;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            Apply();
        }

        private void Update() {
            Apply();
        }

        public float DaylightAt(float sunElevationSine) {
            return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(fullNightBelow, fullDayAbove, sunElevationSine));
        }

        public float TwilightAt(float sunElevationSine) {
            return Mathf.Clamp01(1f - Mathf.Abs(sunElevationSine) / twilightWidth);
        }

        private void Apply() {
            Vector3 sunLocal = simulation.HomeSunDirectionLocal;
            float elevation = sunLocal.y;

            sunLight.transform.rotation = Quaternion.LookRotation(-sunLocal);
            sunLight.intensity = sunIntensity * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.02f, 0.2f, elevation));
            sunLight.color = Color.Lerp(horizonSunColor, highSunColor, Mathf.InverseLerp(0f, 0.5f, elevation));

            float day = DaylightAt(elevation);
            float twilight = TwilightAt(elevation);
            float altitude = Mathf.Max(0f, viewCamera.transform.position.y);
            float highHaze = highHazeDensity * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(highHazeStartAltitude, highHazeFullAltitude, altitude));

            RenderSettings.ambientSkyColor = Color.Lerp(nightSkyAmbient, daySkyAmbient, day);
            RenderSettings.ambientEquatorColor = Color.Lerp(nightEquatorAmbient, dayEquatorAmbient, day);
            RenderSettings.ambientGroundColor = Color.Lerp(nightGroundAmbient, dayGroundAmbient, day);
            RenderSettings.fogDensity = fogDensity / (1f + altitude / fogFalloffAltitude) + highHaze;
            RenderSettings.fogColor = Color.Lerp(Color.Lerp(nightFog, dayFog, day), twilightFog, twilight * 0.7f);
            ApplySky(sunLocal, day, twilight, altitude);

            bool night = elevation < nightLightsBelow;
            foreach (GameObject nightObject in nightObjects) {
                if (nightObject.activeSelf != night) {
                    nightObject.SetActive(night);
                }
            }
        }

        private void ApplySky(Vector3 sunLocal, float day, float twilight, float altitude) {
            Shader.SetGlobalVector(skySunDirectionId, sunLocal);
            Shader.SetGlobalFloat(skyDaylightId, day);
            Shader.SetGlobalFloat(skyTwilightId, twilight);
            Shader.SetGlobalFloat(skyAltitudeId, Mathf.Clamp01(altitude / skyFullAltitude));
            Shader.SetGlobalMatrix(skyLocalToSpaceId, Matrix4x4.Rotate(simulation.HomeLocalToSimulation));
        }
    }
}
