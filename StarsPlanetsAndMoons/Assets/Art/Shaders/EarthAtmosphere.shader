Shader "StarsPlanetsAndMoons/EarthAtmosphere"
{
    Properties
    {
        _ShellToPlanetRatio ("Shell radius / planet radius", Range(1.01, 1.3)) = 1.06
        _ScatterColor ("Scatter colour", Color) = (0.28, 0.58, 1, 1)
        _TwilightColor ("Twilight colour", Color) = (1, 0.5, 0.3, 1)
        _Density ("Density", Range(0, 2)) = 0.3
        _Intensity ("Intensity", Range(0, 4)) = 1.4
        _TwilightWidth ("Twilight width", Range(0.05, 0.6)) = 0.22
        _TwilightStrength ("Twilight strength", Range(0, 1)) = 0.7
        _NightGlow ("Dark side glow", Range(0, 0.2)) = 0.02
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent+1" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Back

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _ShellToPlanetRatio;
                half4 _ScatterColor;
                half4 _TwilightColor;
                half _Density;
                half _Intensity;
                half _TwilightWidth;
                half _TwilightStrength;
                half _NightGlow;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float3 center = float3(unity_ObjectToWorld._m03, unity_ObjectToWorld._m13, unity_ObjectToWorld._m23);
                float shellRadius = 0.5 * length(float3(unity_ObjectToWorld._m00, unity_ObjectToWorld._m10, unity_ObjectToWorld._m20));
                float planetRadius = shellRadius / _ShellToPlanetRatio;

                float3 rayDirection = normalize(input.positionWS - _WorldSpaceCameraPos);
                float tClosest = dot(center - _WorldSpaceCameraPos, rayDirection);
                float3 closest = _WorldSpaceCameraPos + rayDirection * tClosest;
                float missDistance = length(closest - center);

                float shellHalfChord = sqrt(max(shellRadius * shellRadius - missDistance * missDistance, 0));
                bool hitsPlanet = missDistance < planetRadius;
                float planetHalfChord = hitsPlanet ? sqrt(planetRadius * planetRadius - missDistance * missDistance) : 0;
                float pathLength = hitsPlanet ? shellHalfChord - planetHalfChord : 2 * shellHalfChord;

                float3 samplePoint = hitsPlanet ? closest - rayDirection * planetHalfChord : closest;
                float3 sampleNormal = normalize(samplePoint - center);

                float thickness = shellRadius - planetRadius;
                float opacity = 1 - exp(-_Density * pathLength / thickness);

                Light sun = GetMainLight();
                half sunDot = dot(sampleNormal, sun.direction);
                half day = smoothstep(-0.25, 0.35, sunDot);
                half twilight = exp(-pow(sunDot / _TwilightWidth, 2)) * _TwilightStrength;
                half3 scatter = lerp(_ScatterColor.rgb, _TwilightColor.rgb, twilight) * sun.color;
                scatter *= lerp(_NightGlow, 1, day);

                return half4(scatter * opacity * _Intensity, opacity);
            }
            ENDHLSL
        }
    }
}
