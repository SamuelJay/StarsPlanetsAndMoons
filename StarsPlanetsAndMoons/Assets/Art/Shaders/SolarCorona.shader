Shader "StarsPlanetsAndMoons/SolarCorona"
{
    Properties
    {
        _Extent ("Extent (Sun radii, match the quad scale)", Float) = 3.2
        [HDR] _CoronaColor ("Corona", Color) = (1.3, 0.95, 0.6, 1)
        _CoronaIntensity ("Corona intensity", Range(0, 4)) = 0.55
        _CoronaFalloff ("Corona falloff", Range(0.5, 12)) = 4.5
        _HaloIntensity ("Outer halo", Range(0, 2)) = 0.12
        _StreamerStrength ("Streamers", Range(0, 1)) = 0.6
        _StreamerCount ("Streamer frequency", Float) = 5
        [HDR] _RimColor ("Chromosphere rim", Color) = (2.2, 0.8, 0.4, 1)
        _RimWidth ("Rim width (Sun radii)", Range(0.005, 0.1)) = 0.025
        [HDR] _ProminenceColor ("Prominences", Color) = (2.6, 0.7, 0.35, 1)
        _ProminenceStrength ("Prominence strength (0 disables)", Range(0, 2)) = 1
        _ProminenceHeight ("Prominence height (Sun radii)", Range(0.02, 0.5)) = 0.12
        [HDR] _FlareColor ("Flares", Color) = (5, 4.2, 3.2, 1)
        _FlareStrength ("Flare strength (0 disables)", Range(0, 4)) = 1.5
        _FlarePeriod ("Flare check period (s)", Range(2, 60)) = 9
        _FlareChance ("Flare chance per period", Range(0, 1)) = 0.35
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend One One
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "SolarNoise.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Extent;
                half4 _CoronaColor;
                half _CoronaIntensity;
                half _CoronaFalloff;
                half _HaloIntensity;
                half _StreamerStrength;
                float _StreamerCount;
                half4 _RimColor;
                half _RimWidth;
                half4 _ProminenceColor;
                half _ProminenceStrength;
                half _ProminenceHeight;
                half4 _FlareColor;
                half _FlareStrength;
                float _FlarePeriod;
                half _FlareChance;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 offset : TEXCOORD0;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                float3 centre = TransformObjectToWorld(float3(0, 0, 0));
                float size = length(float3(UNITY_MATRIX_M._m00, UNITY_MATRIX_M._m10, UNITY_MATRIX_M._m20));
                float3 towardsCamera = _WorldSpaceCameraPos - centre;
                float distance = length(towardsCamera);
                float3 forward = towardsCamera / distance;
                float3 right = normalize(cross(UNITY_MATRIX_V[1].xyz, forward));
                float3 up = cross(forward, right);
                float3 positionWS = centre + (right * input.positionOS.x + up * input.positionOS.y) * size;
                output.positionCS = TransformWorldToHClip(positionWS);
                float sunRadius = 0.5 * size / _Extent;
                float silhouette = sqrt(saturate(1 - (sunRadius * sunRadius) / (distance * distance)));
                output.offset = input.positionOS.xy * 2 * _Extent * silhouette;
                return output;
            }

            half Flare(float2 direction, float height, float time)
            {
                float cycle = floor(time / _FlarePeriod);
                float phase = frac(time / _FlarePeriod);
                float happens = step(SolarHash(float3(cycle, 1.7, 3.1)), _FlareChance);
                float flareAngle = SolarHash(float3(cycle, 5.3, 0.4)) * TWO_PI;
                float along = saturate(dot(direction, float2(cos(flareAngle), sin(flareAngle))));
                float envelope = smoothstep(0.0, 0.04, phase) * exp(-phase * 7);
                return pow(along, 80) * exp(-height / 0.3) * envelope * happens * _FlareStrength;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float time = _Time.y;
                float radius = length(input.offset);
                float2 direction = input.offset / max(radius, 1e-4);
                float height = max(radius - 1, 0);

                half streamers = SolarNoise(float3(direction * _StreamerCount, time * 0.03));
                streamers = lerp(1, 0.35 + 1.3 * streamers, _StreamerStrength);
                half corona = exp(-height * _CoronaFalloff / streamers) * _CoronaIntensity;
                corona += _HaloIntensity / (1 + 10 * height * height);

                half rim = exp(-(height * height) / (_RimWidth * _RimWidth));

                half activity = smoothstep(0.58, 0.72, SolarNoise(float3(direction * 2.4, time * 0.01 + 3.7)));
                half tongues = SolarNoise(float3(direction * 14, height * 3 - time * 0.06));
                half lift = smoothstep(0.0, 0.01, height) * exp(-height / _ProminenceHeight);
                half prominence = smoothstep(0.5, 0.75, tongues) * activity * lift * _ProminenceStrength;

                half3 colour = _CoronaColor.rgb * corona + _RimColor.rgb * rim + _ProminenceColor.rgb * prominence;
                colour += _FlareColor.rgb * Flare(direction, height, time);
                colour *= 1 - smoothstep(0.75 * _Extent, _Extent, radius);
                return half4(colour, 0);
            }
            ENDHLSL
        }
    }
}
