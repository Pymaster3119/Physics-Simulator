#version 330 core

in vec2 TexCoord;
out vec4 FragColor;

uniform sampler2D u_hudTexture;

void main()
{
    FragColor = texture(u_hudTexture, TexCoord);
}