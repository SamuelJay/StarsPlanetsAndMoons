Shader "StarsPlanetsAndMoons/StorybookSky"
{
    Properties
    {
        _DayZenith ("Day zenith", Color) = (0.2, 0.42, 0.85, 1)
        _TwilightZenith ("Twilight zenith", Color) = (0.24, 0.26, 0.52, 1)
        _NightZenith ("Night zenith", Color) = (0.012, 0.02, 0.06, 1)
        _HighZenith ("High-altitude zenith", Color) = (0.07, 0.2, 0.62, 1)
        _HorizonSharpness ("Horizon sharpness", Range(1, 8)) = 3.2
        _HazeHeight ("Horizon haze height", Range(0.01, 0.5)) = 0.08
        _HazeBrightness ("Horizon haze brightness", Range(0, 1)) = 0.25
        _SunGlowColor ("Twilight glow", Color) = (1, 0.42, 0.18, 1)
        _SunGlowSpread ("Twilight glow focus", Range(1, 32)) = 5
        _SunGlowHeight ("Twilight glow height", Range(0.05, 1)) = 0.3
        [HDR] _SunColor ("Sun disc", Color) = (6, 5, 3.6, 1)
        _SunSize ("Sun angular radius", Range(0.005, 0.1)) = 0.03
        _SunHalo ("Sun halo", Range(0, 2)) = 0.5
        _StarMap ("Star map (sRGB, equirectangular)", 2D) = "black" {}
        _StarBrightness ("Star brightness", Range(0, 4)) = 1.1
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "RenderPipeline" = "UniversalPipeline" "PreviewType" = "Skybox" }
        Pass
        {
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_StarMap); SAMPLER(sampler_StarMap);

            CBUFFER_START(UnityPerMaterial)
                half4 _DayZenith;
                half4 _TwilightZenith;
                half4 _NightZenith;
                half4 _HighZenith;
                half _HorizonSharpness;
                half _HazeHeight;
                half _HazeBrightness;
                half4 _SunGlowColor;
                half _SunGlowSpread;
                half _SunGlowHeight;
                half4 _SunColor;
                half _SunSize;
                half _SunHalo;
                half _StarBrightness;
            CBUFFER_END

            float3 _StorybookSunDirection;
            float _StorybookDaylight;
            float _StorybookTwilight;
            float _StorybookAltitude;
            float4x4 _StorybookLocalToSpace;

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 direction : TEXCOORD0;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.direction = input.positionOS.xyz;
                return output;
            }

            half3 Stars(float3 direction)
            {
                float3 space = mul((float3x3)_StorybookLocalToSpace, direction);
                float2 uv = float2(0.5 + atan2(space.z, space.x) / TWO_PI, 0.5 + asin(clamp(space.y, -1, 1)) / PI);
                float2 dx = ddx(uv);
                float2 dy = ddy(uv);
                dx.x -= round(dx.x);
                dy.x -= round(dy.x);
                return SAMPLE_TEXTURE2D_GRAD(_StarMap, sampler_StarMap, uv, dx, dy).rgb;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float3 direction = normalize(input.direction);
                float3 sun = normalize(_StorybookSunDirection);
                half day = _StorybookDaylight;
                half twilight = _StorybookTwilight;
                half above = saturate(direction.y);

                half3 zenith = lerp(_NightZenith.rgb, _DayZenith.rgb, day);
                zenith = lerp(zenith, _TwilightZenith.rgb, twilight * (1 - 0.6 * day));
                zenith = lerp(zenith, _HighZenith.rgb * max(day, 0.15), _StorybookAltitude * 0.6);
                half3 horizon = unity_FogColor.rgb;

                half3 sky = lerp(zenith, horizon, pow(1 - above, _HorizonSharpness));
                sky += horizon * _HazeBrightness * exp(-abs(direction.y) / _HazeHeight) * (1 - 0.5 * _StorybookAltitude);

                float2 flatDirection = normalize(direction.xz + 1e-5);
                float2 flatSun = normalize(sun.xz + 1e-5);
                half towardsSun = pow(saturate(dot(flatDirection, flatSun) * 0.5 + 0.5), _SunGlowSpread);
                half glowHeight = exp(-max(direction.y, 0) / _SunGlowHeight);
                sky += _SunGlowColor.rgb * towardsSun * glowHeight * twilight;

                half cosine = dot(direction, sun);
                half sunUp = smoothstep(-0.03, 0.02, sun.y) * smoothstep(-0.01, 0.005, direction.y);
                half disc = smoothstep(cos(_SunSize), cos(_SunSize * 0.85), cosine);
                half halo = (pow(saturate(cosine), 400) * 0.6 + pow(saturate(cosine), 24) * 0.25) * _SunHalo;
                half3 sunTint = lerp(_SunGlowColor.rgb, half3(1, 0.95, 0.85), saturate(sun.y * 4));
                sky += (_SunColor.rgb * disc + sunTint * halo * 4) * sunUp;

                half starVisibility = (1 - day) * (1 - 0.7 * twilight) * smoothstep(0.0, 0.2, direction.y);
                UNITY_BRANCH
                if (starVisibility > 0.002)
                {
                    sky += Stars(direction) * _StarBrightness * starVisibility;
                }

                return half4(sky, 1);
            }
            ENDHLSL
        }
    }
}
