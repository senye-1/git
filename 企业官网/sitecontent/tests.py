import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import HomeConfig, Part, Product, SensorMatrixItem


class SiteContentApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_superuser('admin', 'admin@example.com', 'test-pass-123')
        cls.staff = User.objects.create_user('staff', password='test-pass-123', is_staff=True)
        cls.viewer = User.objects.create_user('viewer', password='test-pass-123')

    def request_json(self, method, name, payload=None, url_kwargs=None, **extra):
        url = reverse(name, kwargs=url_kwargs)
        kwargs = {'content_type': 'application/json', **extra}
        if payload is not None:
            kwargs['data'] = json.dumps(payload)
        return getattr(self.client, method)(url, **kwargs)

    def test_defaults_are_seeded_and_publicly_readable(self):
        self.assertEqual(HomeConfig.objects.count(), 1)
        self.assertEqual(Product.objects.count(), 3)
        self.assertEqual(Part.objects.count(), 12)

        home = self.client.get(reverse('sitecontent:home-config')).json()
        self.assertEqual((home['crop'], home['bedCount']), ('番茄苗', 128))
        self.assertEqual(
            HomeConfig.objects.get(pk=1).growth_start_date,
            timezone.localdate() - timedelta(days=17),
        )
        self.assertEqual(
            home['growthStartDate'],
            HomeConfig.objects.get(pk=1).growth_start_date.isoformat(),
        )
        self.assertEqual(len(self.client.get(reverse('sitecontent:products')).json()['items']), 3)
        self.assertEqual(len(self.client.get(reverse('sitecontent:parts')).json()['items']), 12)

    def test_session_and_write_require_permissions(self):
        anonymous = self.client.get(reverse('sitecontent:session')).json()
        self.assertFalse(anonymous['authenticated'])
        self.assertEqual(anonymous['can_edit'], {'home': False, 'products': False, 'parts': False})

        payload = {'crop': '黄瓜苗', 'bedCount': 66}
        self.assertEqual(self.request_json('put', 'sitecontent:home-config', payload).status_code, 403)

        self.client.force_login(self.staff)
        self.assertEqual(self.request_json('put', 'sitecontent:home-config', payload).status_code, 403)
        self.assertFalse(self.client.get(reverse('sitecontent:session')).json()['can_edit']['home'])

    def test_admin_can_persist_home_config(self):
        self.client.force_login(self.admin)
        response = self.request_json(
            'put', 'sitecontent:home-config', {'crop': '黄瓜苗', 'bedCount': 66}
        )
        self.assertEqual(response.status_code, 200)
        config = HomeConfig.objects.get(pk=1)
        self.assertEqual((config.crop, config.bed_count), ('黄瓜苗', 66))
        public = self.client.get(reverse('sitecontent:home-config')).json()
        self.assertEqual((public['crop'], public['bedCount']), ('黄瓜苗', 66))

    def test_admin_can_adjust_growth_start_date(self):
        self.client.force_login(self.admin)
        start = timezone.localdate() - timedelta(days=21)
        response = self.request_json(
            'put',
            'sitecontent:home-config',
            {'crop': '番茄苗', 'bedCount': 128, 'growthStartDate': start.isoformat()},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['growthStartDate'], start.isoformat())
        config = HomeConfig.objects.get(pk=1)
        self.assertEqual(config.growth_start_date, start)
        public = self.client.get(reverse('sitecontent:home-config')).json()
        self.assertEqual(public['growthStartDate'], start.isoformat())

        unchanged = self.request_json(
            'put',
            'sitecontent:home-config',
            {'crop': '黄瓜苗', 'bedCount': 66},
        )
        self.assertEqual(unchanged.status_code, 200)
        self.assertEqual(unchanged.json()['growthStartDate'], start.isoformat())

        future = timezone.localdate() + timedelta(days=1)
        invalid = self.request_json(
            'put',
            'sitecontent:home-config',
            {'crop': '黄瓜苗', 'bedCount': 66, 'growthStartDate': future.isoformat()},
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(HomeConfig.objects.get(pk=1).growth_start_date, start)

        malformed = self.request_json(
            'put',
            'sitecontent:home-config',
            {'crop': '黄瓜苗', 'bedCount': 66, 'growthStartDate': 'not-a-date'},
        )
        self.assertEqual(malformed.status_code, 400)

    def test_sensor_matrix_defaults_are_publicly_readable(self):
        self.assertEqual(SensorMatrixItem.objects.count(), 6)
        response = self.client.get(reverse('sitecontent:sensor-matrix'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['total'], 6)
        self.assertEqual(
            [(item['name'], item['value'], item['level'], item['state']) for item in data['items']],
            [
                ('可见光图像', '1080P · 清晰', 98, '正常'),
                ('多光谱 NDVI', '0.72', 82, '正常'),
                ('空气温度', '23.6 °C', 74, '适宜'),
                ('空气湿度', '68 %RH', 68, '适宜'),
                ('光照强度', '18.5 klx', 88, '充足'),
                ('土壤 EC', '1.4 mS/cm', 62, '正常'),
            ],
        )
        self.assertEqual({item['tone'] for item in data['items']}, {'chip-accent'})
        self.assertEqual({item['icon'] for item in data['items']}, {'camera', 'spark', 'temp', 'drop', 'sun', 'flask'})

    def test_sensor_matrix_can_be_edited_in_admin(self):
        first = SensorMatrixItem.objects.order_by('sort_order', 'id').first()
        self.client.force_login(self.admin)

        changelist = self.client.get(reverse('admin:sitecontent_sensormatrixitem_changelist'))
        self.assertEqual(changelist.status_code, 200)
        change_url = reverse('admin:sitecontent_sensormatrixitem_change', args=[first.pk])
        edited = self.client.post(
            change_url,
            {
                'name': '可见光图像',
                'value': '4K · 清晰',
                'level': '96',
                'icon': 'camera',
                'state': '优良',
                'tone': 'chip-warn',
                'sort_order': '1',
            },
        )
        self.assertEqual(edited.status_code, 302)
        first.refresh_from_db()
        self.assertEqual((first.value, first.level, first.state, first.tone), ('4K · 清晰', 96, '优良', 'chip-warn'))

        added = SensorMatrixItem.objects.create(
            name='叶绿素荧光',
            value='Fv/Fm 0.81',
            level=90,
            icon='leaf',
            state='优良',
            tone='chip-warn',
            sort_order=0,
        )
        removed = SensorMatrixItem.objects.order_by('-sort_order', '-id').first()
        removed.delete()

        self.client.logout()
        data = self.client.get(reverse('sitecontent:sensor-matrix')).json()
        self.assertEqual(data['total'], 6)
        self.assertEqual(data['items'][0]['id'], added.pk)
        self.assertEqual(data['items'][0]['name'], '叶绿素荧光')
        self.assertEqual(data['items'][0]['icon'], 'leaf')
        changed = next(item for item in data['items'] if item['id'] == first.pk)
        self.assertEqual(changed['value'], '4K · 清晰')
        self.assertEqual(changed['level'], 96)
        self.assertEqual(changed['state'], '优良')
        self.assertEqual(changed['tone'], 'chip-warn')
        self.assertNotIn(removed.pk, [item['id'] for item in data['items']])

    def test_admin_can_create_update_and_delete_product(self):
        self.client.force_login(self.admin)
        payload = {
            'name': '测试产品',
            'catKey': 'software',
            'icon': 'chart',
            'tag': '测试',
            'summary': '测试产品简介',
            'features': [{'label': '部署周期', 'value': '2 周'}],
            'points': ['支持后台保存'],
        }
        created = self.request_json('post', 'sitecontent:products', payload)
        self.assertEqual(created.status_code, 201)
        key = created.json()['item']['id']
        self.assertTrue(Product.objects.filter(key=key, name='测试产品').exists())

        payload['name'] = '修改后的产品'
        updated = self.request_json(
            'put', 'sitecontent:product-detail', payload, url_kwargs={'key': key}
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(Product.objects.get(key=key).name, '修改后的产品')

        deleted = self.request_json(
            'delete', 'sitecontent:product-detail', url_kwargs={'key': key}
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(Product.objects.filter(key=key).exists())

    def test_admin_can_create_update_and_delete_part(self):
        self.client.force_login(self.admin)
        payload = {
            'name': '测试零件',
            'model': 'TEST-01',
            'cat': 'sensor',
            'icon': 'temp',
            'specs': ['测试规格'],
        }
        created = self.request_json('post', 'sitecontent:parts', payload)
        self.assertEqual(created.status_code, 201)
        key = created.json()['item']['id']

        payload['name'] = '修改后的零件'
        updated = self.request_json(
            'put', 'sitecontent:part-detail', payload, url_kwargs={'key': key}
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(Part.objects.get(key=key).name, '修改后的零件')

        deleted = self.request_json(
            'delete', 'sitecontent:part-detail', url_kwargs={'key': key}
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(Part.objects.filter(key=key).exists())

    def test_legacy_import_only_runs_while_data_is_default(self):
        self.client.force_login(self.admin)

        item = {
            'id': 'legacy-product',
            'name': '旧浏览器产品',
            'catKey': 'hardware',
            'icon': 'camera',
            'tag': '旧数据',
            'summary': '来自 localStorage 的产品',
            'features': [{'label': '来源', 'value': 'localStorage'}],
            'points': ['一次性迁移'],
        }
        first = self.request_json(
            'post', 'sitecontent:products-import-legacy', {'items': [item]}
        )
        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()['imported'])
        self.assertEqual(list(Product.objects.values_list('key', flat=True)), ['legacy-product'])

        second = self.request_json(
            'post', 'sitecontent:products-import-legacy', {'items': [item]}
        )
        self.assertFalse(second.json()['imported'])
        self.assertEqual(Product.objects.count(), 1)

        home = self.request_json(
            'post', 'sitecontent:home-config-import-legacy', {'crop': '辣椒苗', 'bedCount': 77}
        )
        self.assertTrue(home.json()['imported'])
        again = self.request_json(
            'post', 'sitecontent:home-config-import-legacy', {'crop': '茄子苗', 'bedCount': 88}
        )
        self.assertFalse(again.json()['imported'])
        config = HomeConfig.objects.get(pk=1)
        self.assertEqual((config.crop, config.bed_count), ('辣椒苗', 77))

    def test_write_api_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        url = reverse('sitecontent:home-config')
        data = json.dumps({'crop': '黄瓜苗', 'bedCount': 66})
        blocked = client.put(url, data=data, content_type='application/json')
        self.assertEqual(blocked.status_code, 403)

        client.get(reverse('sitecontent:session'))
        token = client.cookies['csrftoken'].value
        allowed = client.put(
            url,
            data=data,
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(allowed.status_code, 200)

        proxied = client.put(
            url,
            data=data,
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN='http://127.0.0.1:5173',
        )
        self.assertEqual(proxied.status_code, 200)
