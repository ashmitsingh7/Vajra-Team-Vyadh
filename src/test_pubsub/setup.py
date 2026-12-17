from setuptools import find_packages, setup

package_name = 'test_pubsub'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/web',
         ['web/control.html']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='mahendra',
    maintainer_email='mahendrapotti7@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'keyboard_teleop = test_pubsub.keyboard_teleop:main',
            'web_control = test_pubsub.web_control:main',
        ],
    },
)
