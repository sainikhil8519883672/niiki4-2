from jinja2 import Template

template_string = """
{% if homework %}
<table>
    {% for record in homework %}
    <tr>
        <td>{{ record[0] }}</td>
        <td>{{ record[1] }}</td>
        <td>{{ record[2][:10] if record[2] else '-' }}</td>
        <td>
            {% set hw_status = record[3].strip() %}
            {{ hw_status }}
        </td>
        <td><strong>{{ record[4] or '-' }}</strong></td>
    </tr>
    {% endfor %}
</table>
{% else %}
<p>No homework records found</p>
{% endif %}
"""

template = Template(template_string)
homework_data = [
    ('Science', 'Record.', '2024-09-10', '❌', 'C-')
]

print("Output:")
print(template.render(homework=homework_data))

print("\nEmpty Output:")
print(template.render(homework=[]))
