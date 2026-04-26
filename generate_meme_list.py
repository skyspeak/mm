import os
import yaml

templates_dir = 'templates'
output_file = 'meme_list.md'

with open(output_file, 'w') as f:
    f.write('# Meme Templates\n\n')
    
    for item in sorted(os.listdir(templates_dir)):
        item_path = os.path.join(templates_dir, item)
        if os.path.isdir(item_path) and not item.startswith('_'):
            config_path = os.path.join(item_path, 'config.yml')
            
            # Find image file
            image_file = None
            for file in os.listdir(item_path):
                if file.endswith(('.jpg', '.png', '.jpeg', '.gif')):
                    image_file = file
                    break
            
            if os.path.exists(config_path) and image_file:
                name = item
                source = ''
                keywords = []
                
                # Parse manually to avoid yaml issues
                with open(config_path, 'r') as config_f:
                    for line in config_f:
                        line = line.strip()
                        if line.startswith('name:'):
                            name = line.split('name:', 1)[1].strip().strip("'\"")
                        elif line.startswith('source:'):
                            source = line.split('source:', 1)[1].strip().strip("'\"")
                
                f.write(f'## {name}\n\n')
                f.write(f'**Folder:** `{item}`\n\n')
                if source:
                    f.write(f'**Source:** <{source}>\n\n')
                
                image_path = os.path.join(item_path, image_file)
                f.write(f'![{name}]({image_path})\n\n')
                f.write('---\n\n')

print("Markdown file generated!")
