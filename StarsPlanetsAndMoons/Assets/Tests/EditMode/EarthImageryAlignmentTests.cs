using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace StarsPlanetsAndMoons.Tests {
    public class EarthImageryAlignmentTests {
        private const string OceanMaskPath = "/Art/Earth/EarthOceanMask.jpg";
        private const string SphereMeshPath = "Assets/Art/Earth/PlanetSphere.asset";
        private const float OceanThreshold = 0.5f;

        private Texture2D oceanMask;
        private Mesh sphere;

        [OneTimeSetUp]
        public void LoadImagery() {
            oceanMask = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            Assert.IsTrue(ImageConversion.LoadImage(oceanMask, File.ReadAllBytes(Application.dataPath + OceanMaskPath)));
            sphere = AssetDatabase.LoadAssetAtPath<Mesh>(SphereMeshPath);
            Assert.IsNotNull(sphere, SphereMeshPath);
        }

        [OneTimeTearDown]
        public void ReleaseImagery() {
            Object.DestroyImmediate(oceanMask);
        }

        [TestCase(52f, -1f, false, TestName = "EnglishMidlandsAreLand")]
        [TestCase(52f, -15f, true, TestName = "AtlanticWestOfIrelandIsOcean")]
        [TestCase(40f, -100f, false, TestName = "KansasIsLand")]
        [TestCase(40f, -130f, true, TestName = "NorthPacificIsOcean")]
        [TestCase(-25f, 135f, false, TestName = "AustralianInteriorIsLand")]
        [TestCase(-25f, 160f, true, TestName = "CoralSeaIsOcean")]
        [TestCase(0f, 22f, false, TestName = "CongoBasinIsLand")]
        [TestCase(0f, -20f, true, TestName = "EquatorialAtlanticIsOcean")]
        public void SphereUvsPlaceImageryWhereTheSimulationPutsLatitudeAndLongitude(float latitude, float longitude, bool expectOcean) {
            Vector3 direction = EarthModel.SurfaceDirection(latitude, longitude);
            Vector2 uv = SphereUvOf(direction);
            bool isOcean = oceanMask.GetPixelBilinear(uv.x, uv.y).r > OceanThreshold;
            Assert.AreEqual(expectOcean, isOcean);
        }

        private Vector2 SphereUvOf(Vector3 direction) {
            Vector3[] vertices = sphere.vertices;
            Vector2[] uvs = sphere.uv;
            int nearest = 0;
            float bestAlignment = float.MinValue;
            for (int vertexIndex = 0; vertexIndex < vertices.Length; vertexIndex++) {
                float alignment = Vector3.Dot(vertices[vertexIndex].normalized, direction);
                if (alignment > bestAlignment) {
                    bestAlignment = alignment;
                    nearest = vertexIndex;
                }
            }
            return uvs[nearest];
        }
    }
}
